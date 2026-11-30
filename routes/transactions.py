
from flask import Blueprint, request, session
from database import get_db_connection
from routes.decorators import login_required
from api_responses import success_response, error_response

transactions_bp = Blueprint("transactions", __name__)


# 1. GET MY TRANSACTIONS
@transactions_bp.route("/api/transactions", methods=["GET"])
@login_required
def get_my_transactions():
    user_id = session["user_id"]

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    t.transaction_id,
                    t.product_id,
                    t.bid_id,
                    t.farmer_id,
                    t.buyer_id,
                    t.quantity,
                    t.price_per_unit,
                    t.total_amount,
                    t.payment_status,
                    t.status,
                    t.created_at,
                    p.crop_name
                FROM transactions t
                JOIN products p ON t.product_id = p.product_id
                WHERE t.farmer_id = %s OR t.buyer_id = %s
                ORDER BY t.created_at DESC
            """, (user_id, user_id))

            transactions = cur.fetchall()

        return success_response(
            data={"transactions": transactions},
            message="Transactions retrieved successfully"
        )
    except Exception:
        return error_response("Failed to retrieve transactions", 500)
    finally:
        conn.close()


# 2. GET TRANSACTION DETAILS
@transactions_bp.route(
    "/api/transactions/<int:transaction_id>",
    methods=["GET"]
)
@login_required
def get_transaction_details(transaction_id):
    user_id = session["user_id"]
    role = session.get("role")

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    t.*,
                    p.crop_name
                FROM transactions t
                JOIN products p ON t.product_id = p.product_id
                WHERE t.transaction_id = %s
            """, (transaction_id,))

            transaction = cur.fetchone()

        if not transaction:
            return error_response("Transaction not found", 404)

        if (
            role != "admin"
            and user_id not in (
                transaction["farmer_id"],
                transaction["buyer_id"]
            )
        ):
            return error_response("Permission denied", 403)

        return success_response(
            data={"transaction": transaction},
            message="Transaction details retrieved successfully"
        )
    except Exception:
        return error_response("Failed to retrieve transaction", 500)
    finally:
        conn.close()


# 3. UPDATE TRANSACTION STATUS
@transactions_bp.route(
    "/api/transactions/<int:transaction_id>/status",
    methods=["PATCH"]
)
@login_required
def update_transaction_status(transaction_id):
    user_id = session["user_id"]
    role = session.get("role")

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if new_status not in ("processing", "completed", "cancelled"):
        return error_response("Invalid transaction status")

    # Proposed workflow; confirm with the team.
    allowed_transitions = {
        "confirmed": ["processing", "cancelled"],
        "processing": ["completed", "cancelled"],
        "completed": [],
        "cancelled": []
    }

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT *
                FROM transactions
                WHERE transaction_id = %s
                FOR UPDATE
            """, (transaction_id,))

            transaction = cur.fetchone()

            if not transaction:
                conn.rollback()
                return error_response("Transaction not found", 404)

            is_admin = role == "admin"
            is_participant = user_id in (
                transaction["farmer_id"],
                transaction["buyer_id"]
            )

            if not (is_admin or is_participant):
                conn.rollback()
                return error_response("Permission denied", 403)

            current_status = transaction["status"]

            if new_status not in allowed_transitions.get(
                current_status, []
            ):
                conn.rollback()
                return error_response(
                    f"Cannot change status from {current_status} to {new_status}",
                    409
                )

            cur.execute("""
                UPDATE transactions
                SET status = %s
                WHERE transaction_id = %s
            """, (new_status, transaction_id))

        conn.commit()

        return success_response(
            data={
                "transaction_id": transaction_id,
                "status": new_status
            },
            message="Transaction status updated successfully"
        )

    except Exception:
        conn.rollback()
        return error_response("Failed to update transaction status", 500)

    finally:
        conn.close()
