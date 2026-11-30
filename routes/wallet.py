from decimal import Decimal, InvalidOperation
from uuid import uuid4

from flask import Blueprint, current_app, request, session

from api_responses import error_response, success_response
from database import get_db_connection
from routes.decorators import role_required
from services.reward_service import SUCCESSFUL_TRANSACTION_POINTS, award_points


wallet_bp = Blueprint("wallet", __name__, url_prefix="/api/wallet")

MAX_WALLET_AMOUNT = Decimal("999999999999.99")


def validate_deposit_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    raw_amount = payload.get("amount")

    if isinstance(raw_amount, bool) or raw_amount is None:
        return None, "amount must be a positive number"

    try:
        amount = Decimal(str(raw_amount))
    except (InvalidOperation, ValueError):
        return None, "amount must be a positive number"

    if not amount.is_finite() or amount <= 0:
        return None, "amount must be a positive number"

    if amount > MAX_WALLET_AMOUNT:
        return None, "amount is too large"

    if amount.as_tuple().exponent < -2:
        return None, "amount can have at most two decimal places"

    return {"amount": amount}, None


def validate_transaction_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    transaction_id = payload.get("transaction_id")

    if (
        isinstance(transaction_id, bool)
        or not isinstance(transaction_id, int)
        or transaction_id <= 0
    ):
        return None, "transaction_id must be a positive integer"

    return {"transaction_id": transaction_id}, None


@wallet_bp.route("", methods=["GET"])
@role_required("buyer")
def get_wallet():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT wallet_id, balance
                FROM wallets
                WHERE buyer_id = %s
                """,
                (session["user_id"],),
            )
            wallet = cursor.fetchone()

        if wallet is None:
            return error_response(
                message="Wallet not found",
                status_code=404,
            )

        return success_response(
            data={
                "wallet_id": wallet["wallet_id"],
                "balance": str(wallet["balance"]),
            },
            message="Wallet retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Wallet lookup failed")
        return error_response(
            message="Unable to retrieve wallet",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()
@wallet_bp.route("/history", methods=["GET"])
@role_required("buyer")
def wallet_history():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    wt.wallet_transaction_id,
                    wt.transaction_id,
                    wt.amount,
                    wt.transaction_type,
                    wt.status,
                    wt.reference_number,
                    wt.description,
                    wt.created_at
                FROM wallet_transactions AS wt
                JOIN wallets AS w
                    ON w.wallet_id = wt.wallet_id
                WHERE w.buyer_id = %s
                ORDER BY wt.created_at DESC, wt.wallet_transaction_id DESC
                """,
                (session["user_id"],),
            )
            rows = cursor.fetchall()

        transactions = [
            {
                "wallet_transaction_id": row["wallet_transaction_id"],
                "transaction_id": row["transaction_id"],
                "amount": str(row["amount"]),
                "transaction_type": row["transaction_type"],
                "status": row["status"],
                "reference_number": row["reference_number"],
                "description": row["description"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

        return success_response(
            data={"transactions": transactions},
            message="Wallet history retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Wallet history lookup failed")
        return error_response(
            message="Unable to retrieve wallet history",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()

@wallet_bp.route("/deposit", methods=["POST"])
@role_required("buyer")
def deposit_demo_funds():
    payload = request.get_json(silent=True)
    deposit_data, error_message = validate_deposit_payload(payload)

    if error_message:
        return error_response(
            message=error_message,
            status_code=400,
        )

    connection = None

    try:
        connection = get_db_connection()
        connection.begin()

        buyer_id = session["user_id"]
        amount = deposit_data["amount"]

        with connection.cursor() as cursor:
            # Lock the buyer row so two first deposits can't create two wallets.
            cursor.execute(
                """
                SELECT user_id, role
                FROM users
                WHERE user_id = %s
                FOR UPDATE
                """,
                (buyer_id,),
            )
            buyer = cursor.fetchone()

            if buyer is None or buyer["role"] != "buyer":
                connection.rollback()
                return error_response(
                    message="Buyer account not found",
                    status_code=403,
                )

            cursor.execute(
                """
                SELECT wallet_id, balance
                FROM wallets
                WHERE buyer_id = %s
                FOR UPDATE
                """,
                (buyer_id,),
            )
            wallet = cursor.fetchone()

            if wallet is None:
                cursor.execute(
                    """
                    INSERT INTO wallets (buyer_id, balance)
                    VALUES (%s, %s)
                    """,
                    (buyer_id, Decimal("0.00")),
                )
                wallet_id = cursor.lastrowid
                current_balance = Decimal("0.00")
            else:
                wallet_id = wallet["wallet_id"]
                current_balance = wallet["balance"]

            new_balance = current_balance + amount
            if new_balance > MAX_WALLET_AMOUNT:
                connection.rollback()
                return error_response(
                    message="Wallet balance would exceed the supported maximum",
                    status_code=400,
                )

            cursor.execute(
                """
                UPDATE wallets
                SET balance = %s
                WHERE wallet_id = %s
                """,
                (new_balance, wallet_id),
            )

            cursor.execute(
                """
                INSERT INTO wallet_transactions (
                    wallet_id,
                    amount,
                    transaction_type,
                    status,
                    reference_number,
                    description
                )
                VALUES (%s, %s, 'deposit', 'successful', %s, %s)
                """,
                (
                    wallet_id,
                    amount,
                    f"demo-deposit-{uuid4().hex}",
                    "Demo funding only; no real money transferred.",
                ),
            )
            wallet_transaction_id = cursor.lastrowid

        connection.commit()

        return success_response(
            data={
                "wallet_transaction_id": wallet_transaction_id,
                "balance": str(new_balance),
                "transaction_type": "deposit",
                "is_demo": True,
            },
            message="Demo funds added; no real money was transferred",
        )

    except Exception:
        if connection is not None:
            connection.rollback()

        current_app.logger.exception("Demo wallet deposit failed")
        return error_response(
            message="Unable to add demo funds",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()

@wallet_bp.route("/pay", methods=["POST"])
@role_required("buyer")
def pay_for_transaction():
    payload = request.get_json(silent=True)
    payment_data, error_message = validate_transaction_payload(payload)

    if error_message:
        return error_response(message=error_message, status_code=400)

    connection = None

    try:
        connection = get_db_connection()
        connection.begin()

        buyer_id = session["user_id"]
        transaction_id = payment_data["transaction_id"]

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT transaction_id, buyer_id, farmer_id, total_amount, payment_status
                FROM transactions
                WHERE transaction_id = %s
                FOR UPDATE
                """,
                (transaction_id,),
            )
            sale = cursor.fetchone()

            if sale is None or sale["buyer_id"] != buyer_id:
                connection.rollback()
                return error_response(
                    message="Sale transaction not found",
                    status_code=404,
                )

            if sale["payment_status"] != "pending":
                connection.rollback()
                return error_response(
                    message="This sale has already been paid or refunded",
                    status_code=409,
                )

            cursor.execute(
                """
                SELECT wallet_id, balance
                FROM wallets
                WHERE buyer_id = %s
                FOR UPDATE
                """,
                (buyer_id,),
            )
            wallet = cursor.fetchone()

            if wallet is None:
                connection.rollback()
                return error_response(
                    message="Wallet not found",
                    status_code=404,
                )

            amount = sale["total_amount"]

            if wallet["balance"] < amount:
                connection.rollback()
                return error_response(
                    message="Insufficient wallet balance",
                    status_code=400,
                )

            new_balance = wallet["balance"] - amount

            cursor.execute(
                "UPDATE wallets SET balance = %s WHERE wallet_id = %s",
                (new_balance, wallet["wallet_id"]),
            )
            cursor.execute(
                """
                INSERT INTO wallet_transactions (
                    wallet_id, transaction_id, amount, transaction_type,
                    status, reference_number, description
                )
                VALUES (%s, %s, %s, 'payment', 'successful', %s, %s)
                """,
                (
                    wallet["wallet_id"],
                    transaction_id,
                    amount,
                    f"sale-payment-{uuid4().hex}",
                    f"Payment for sale transaction {transaction_id}",
                ),
            )
            cursor.execute(
                """
                UPDATE transactions
                SET payment_status = 'paid'
                WHERE transaction_id = %s
                """,
                (transaction_id,),
            )

        award_points(
            connection, buyer_id, SUCCESSFUL_TRANSACTION_POINTS,
            f"Reward for completed transaction {transaction_id}",
            "transaction", transaction_id
        )
        award_points(
            connection, sale["farmer_id"], SUCCESSFUL_TRANSACTION_POINTS,
            f"Reward for completed transaction {transaction_id}",
            "transaction", transaction_id
        )
        connection.commit()

        return success_response(
            data={
                "transaction_id": transaction_id,
                "amount": str(amount),
                "balance": str(new_balance),
                "payment_status": "paid",
            },
            message="Payment completed successfully",
        )

    except Exception:
        if connection is not None:
            connection.rollback()

        current_app.logger.exception("Wallet payment failed")
        return error_response(
            message="Unable to complete payment",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()

@wallet_bp.route("/refund", methods=["POST"])
@role_required("admin")
def refund_payment():
    payload = request.get_json(silent=True)
    refund_data, error_message = validate_transaction_payload(payload)

    if error_message:
        return error_response(message=error_message, status_code=400)

    connection = None

    try:
        connection = get_db_connection()
        connection.begin()

        transaction_id = refund_data["transaction_id"]

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT transaction_id, buyer_id, payment_status
                FROM transactions
                WHERE transaction_id = %s
                FOR UPDATE
                """,
                (transaction_id,),
            )
            sale = cursor.fetchone()

            if sale is None:
                connection.rollback()
                return error_response(
                    message="Sale transaction not found",
                    status_code=404,
                )

            if sale["payment_status"] != "paid":
                connection.rollback()
                return error_response(
                    message="Only paid transactions can be refunded",
                    status_code=409,
                )

            cursor.execute(
                """
                SELECT wallet_transaction_id, wallet_id, amount
                FROM wallet_transactions
                WHERE transaction_id = %s
                    AND transaction_type = 'payment'
                    AND status = 'successful'
                LIMIT 1
                FOR UPDATE
                """,
                (transaction_id,),
            )
            payment = cursor.fetchone()

            if payment is None:
                connection.rollback()
                return error_response(
                    message="No successful wallet payment was found",
                    status_code=409,
                )

            cursor.execute(
                """
                SELECT wallet_id, balance
                FROM wallets
                WHERE wallet_id = %s AND buyer_id = %s
                FOR UPDATE
                """,
                (payment["wallet_id"], sale["buyer_id"]),
            )
            wallet = cursor.fetchone()

            if wallet is None:
                connection.rollback()
                return error_response(
                    message="Buyer wallet not found",
                    status_code=404,
                )

            amount = payment["amount"]
            new_balance = wallet["balance"] + amount
            if new_balance > MAX_WALLET_AMOUNT:
                connection.rollback()
                return error_response(
                    message="Refund would exceed the supported wallet balance",
                    status_code=409,
                )

            cursor.execute(
                """
                UPDATE wallets
                SET balance = %s
                WHERE wallet_id = %s
                """,
                (new_balance, wallet["wallet_id"]),
            )
            cursor.execute(
                """
                INSERT INTO wallet_transactions (
                    wallet_id, transaction_id, amount, transaction_type,
                    status, reference_number, description
                )
                VALUES (%s, %s, %s, 'refund', 'successful', %s, %s)
                """,
                (
                    wallet["wallet_id"],
                    transaction_id,
                    amount,
                    f"sale-refund-{uuid4().hex}",
                    f"Refund for sale transaction {transaction_id}",
                ),
            )
            cursor.execute(
                """
                UPDATE transactions
                SET payment_status = 'refunded'
                WHERE transaction_id = %s
                """,
                (transaction_id,),
            )

        connection.commit()

        return success_response(
            data={
                "transaction_id": transaction_id,
                "amount": str(amount),
                "balance": str(new_balance),
                "payment_status": "refunded",
            },
            message="Refund completed successfully",
        )

    except Exception:
        if connection is not None:
            connection.rollback()

        current_app.logger.exception("Wallet refund failed")
        return error_response(
            message="Unable to complete refund",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()
