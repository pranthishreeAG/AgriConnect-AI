from flask import Blueprint, current_app, request, session

from api_responses import error_response, success_response
from database import get_db_connection
from routes.decorators import login_required, role_required
from services.reward_service import available_points, record_redemption


rewards_bp = Blueprint("rewards", __name__, url_prefix="/api/rewards")


def _positive_integer(value):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
    )


def validate_earn_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    points = payload.get("points")
    reason = payload.get("reason")

    if not _positive_integer(points):
        return None, "points must be a positive integer"

    if not isinstance(reason, str) or not reason.strip():
        return None, "reason is required"

    reason = reason.strip()
    if len(reason) > 255:
        return None, "reason must be 255 characters or fewer"

    reference_type = payload.get("reference_type")
    if reference_type is not None:
        if not isinstance(reference_type, str):
            return None, "reference_type must be text"
        reference_type = reference_type.strip() or None
        if reference_type is not None and len(reference_type) > 50:
            return None, "reference_type must be 50 characters or fewer"

    reference_id = payload.get("reference_id")
    if reference_id is not None and not _positive_integer(reference_id):
        return None, "reference_id must be a positive integer"

    return {
        "points": points,
        "reason": reason,
        "reference_type": reference_type,
        "reference_id": reference_id,
    }, None


def validate_redeem_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    points = payload.get("points")
    equipment_id = payload.get("equipment_id")

    if not _positive_integer(points):
        return None, "points must be a positive integer"

    if not _positive_integer(equipment_id):
        return None, "equipment_id must be a positive integer"

    return {
        "points": points,
        "equipment_id": equipment_id,
    }, None


@rewards_bp.route("", methods=["GET"])
@login_required
def get_reward_balance():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COALESCE(
                        SUM(CASE WHEN entry_type = 'earned' THEN points ELSE 0 END),
                        0
                    ) AS earned_points,
                    COALESCE(
                        SUM(CASE WHEN entry_type = 'redeemed' THEN points ELSE 0 END),
                        0
                    ) AS redeemed_points
                FROM rewards
                WHERE user_id = %s
                """,
                (session["user_id"],),
            )
            totals = cursor.fetchone()

        earned_points = int(totals["earned_points"] or 0)
        redeemed_points = int(totals["redeemed_points"] or 0)

        return success_response(
            data={
                "earned_points": earned_points,
                "redeemed_points": redeemed_points,
                "available_points": earned_points - redeemed_points,
            },
            message="Reward balance retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Reward balance lookup failed")
        return error_response(
            message="Unable to retrieve reward balance",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()


@rewards_bp.route("/history", methods=["GET"])
@login_required
def reward_history():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    reward_id,
                    points,
                    entry_type,
                    reason,
                    reference_type,
                    reference_id,
                    created_at
                FROM rewards
                WHERE user_id = %s
                ORDER BY created_at DESC, reward_id DESC
                """,
                (session["user_id"],),
            )
            rows = cursor.fetchall()

        history = [
            {
                "reward_id": row["reward_id"],
                "points": row["points"],
                "entry_type": row["entry_type"],
                "reason": row["reason"],
                "reference_type": row["reference_type"],
                "reference_id": row["reference_id"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

        return success_response(
            data={"history": history},
            message="Reward history retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Reward history lookup failed")
        return error_response(
            message="Unable to retrieve reward history",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()
@rewards_bp.route("/redeem", methods=["POST"])
@role_required("buyer")
def redeem_rewards():
    payload = request.get_json(silent=True)
    redemption, error_message = validate_redeem_payload(payload)
    if error_message:
        return error_response(error_message, 400)

    connection = None
    try:
        connection = get_db_connection()
        connection.begin()
        user_id = session["user_id"]

        with connection.cursor() as cursor:
            # Serialize point deductions for this user.
            cursor.execute(
                "SELECT user_id FROM users WHERE user_id = %s FOR UPDATE",
                (user_id,),
            )
            if cursor.fetchone() is None:
                connection.rollback()
                return error_response("User account not found", 404)

            cursor.execute(
                """SELECT equipment_id, name, price, stock_quantity,
                          points_required, status
                   FROM equipment WHERE equipment_id = %s FOR UPDATE""",
                (redemption["equipment_id"],),
            )
            equipment = cursor.fetchone()
            if equipment is None:
                connection.rollback()
                return error_response("Equipment not found", 404)

            points_required = int(equipment["points_required"] or 0)
            if points_required <= 0 or redemption["points"] != points_required:
                connection.rollback()
                return error_response(
                    "points must equal the full points_required cost for one item",
                    400,
                )

            if equipment["status"] != "available" or equipment["stock_quantity"] < 1:
                connection.rollback()
                return error_response("Equipment is unavailable", 409)

            balance = available_points(cursor, user_id)
            if balance < points_required:
                connection.rollback()
                return error_response("Insufficient reward points", 400)

            price = equipment["price"]
            remaining_stock = equipment["stock_quantity"] - 1
            new_status = "unavailable" if remaining_stock == 0 else "available"
            cursor.execute(
                """INSERT INTO equipment_orders
                   (buyer_id, equipment_id, quantity, unit_price,
                    discount_amount, total_amount)
                   VALUES (%s, %s, 1, %s, %s, 0.00)""",
                (user_id, equipment["equipment_id"], price, price),
            )
            order_id = cursor.lastrowid
            cursor.execute(
                "UPDATE equipment SET stock_quantity = %s, status = %s WHERE equipment_id = %s",
                (remaining_stock, new_status, equipment["equipment_id"]),
            )
            record_redemption(
                cursor,
                user_id,
                points_required,
                order_id,
                equipment["name"],
            )
            remaining_points = balance - points_required

        connection.commit()
        return success_response(
            data={
                "equipment_order_id": order_id,
                "equipment_id": equipment["equipment_id"],
                "quantity": 1,
                "points_redeemed": points_required,
                "remaining_points": remaining_points,
                "unit_price": str(price),
                "discount_amount": str(price),
                "total_amount": "0.00",
                "status": "pending",
            },
            message="Equipment redeemed with reward points",
            status_code=201,
        )
    except Exception:
        if connection is not None:
            connection.rollback()
        current_app.logger.exception("Equipment reward redemption failed")
        return error_response("Unable to redeem equipment", 500)
    finally:
        if connection is not None:
            connection.close()
