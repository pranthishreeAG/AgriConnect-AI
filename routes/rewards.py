from flask import Blueprint, current_app, session

from api_responses import error_response, success_response
from database import get_db_connection
from routes.decorators import login_required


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