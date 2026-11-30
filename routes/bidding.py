
from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, session

from database import get_db_connection
from routes.decorators import role_required
from api_responses import success_response, error_response


bidding_bp = Blueprint("bidding", __name__)


def parse_positive_decimal(value):
    """Convert a value to a finite positive Decimal."""
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number <= 0:
            return None
        return number
    except (InvalidOperation, TypeError, ValueError):
        return None


# 1. PLACE BID
@bidding_bp.route("/api/bids", methods=["POST"])
@role_required("buyer")
def place_bid():
    data = request.get_json(silent=True) or {}

    product_id = data.get("product_id")
    bid_amount = parse_positive_decimal(data.get("bid_amount"))
    quantity = parse_positive_decimal(data.get("quantity"))

    if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
        return error_response("Valid product_id is required", 400)

    if bid_amount is None or quantity is None:
        return error_response("Valid positive bid_amount and quantity are required", 400)

    buyer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            # Lock the product while checking availability.
            cursor.execute(
                """
                SELECT product_id, farmer_id, minimum_price,
                       quantity, status
                FROM products
                WHERE product_id = %s
                FOR UPDATE
                """,
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                conn.rollback()
                return error_response("Product not found", 404)

            if product["status"] != "open":
                conn.rollback()
                return error_response("Product is not open for bidding", 400)

            if product["farmer_id"] == buyer_id:
                conn.rollback()
                return error_response("You cannot bid on your own product", 403)

            if bid_amount < Decimal(str(product["minimum_price"])):
                conn.rollback()
                return error_response("Bid amount is below the minimum price", 400)

            if quantity > Decimal(str(product["quantity"])):
                conn.rollback()
                return error_response("Bid quantity exceeds available product quantity", 400)

            cursor.execute(
                """
                SELECT bid_id, bid_amount, quantity, status
                FROM bids
                WHERE product_id = %s AND buyer_id = %s
                FOR UPDATE
                """,
                (product_id, buyer_id)
            )
            existing = cursor.fetchone()

            if existing:
                if existing["status"] != "active":
                    conn.rollback()
                    return error_response(
                        "A bid already exists for this product and cannot be replaced",
                        409
                    )

                cursor.execute(
                    """
                    INSERT INTO bid_history
                    (bid_id, old_amount, new_amount, old_quantity, new_quantity)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        existing["bid_id"],
                        existing["bid_amount"],
                        bid_amount,
                        existing["quantity"],
                        quantity
                    )
                )

                cursor.execute(
                    """
                    UPDATE bids
                    SET bid_amount = %s, quantity = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE bid_id = %s
                    """,
                    (bid_amount, quantity, existing["bid_id"])
                )

                bid_id = existing["bid_id"]
                message = "Existing bid updated successfully"

            else:
                cursor.execute(
                    """
                    INSERT INTO bids
                    (product_id, buyer_id, bid_amount, quantity, status)
                    VALUES (%s, %s, %s, %s, 'active')
                    """,
                    (product_id, buyer_id, bid_amount, quantity)
                )

                bid_id = cursor.lastrowid
                message = "Bid placed successfully"

        conn.commit()
        return success_response(
            {
                "bid_id": bid_id,
                "product_id": product_id,
                "bid_amount": str(bid_amount),
                "quantity": str(quantity),
                "status": "active"
            },
            message,
            201
        )

    except Exception:
        conn.rollback()
        return error_response("Unable to place bid", 500)
    finally:
        conn.close()


# 2. GET BIDS FOR A PRODUCT
@bidding_bp.route("/api/products/<int:product_id>/bids", methods=["GET"])
@role_required("farmer")
def get_product_bids(product_id):
    farmer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT product_id, farmer_id
                FROM products
                WHERE product_id = %s
                """,
                (product_id,)
            )
            product = cursor.fetchone()

            if not product:
                return error_response("Product not found", 404)

            if product["farmer_id"] != farmer_id:
                return error_response("You do not own this product listing", 403)

            cursor.execute(
                """
                SELECT b.bid_id, b.product_id, b.buyer_id,
                       u.full_name AS buyer_name,
                       b.bid_amount, b.quantity, b.status,
                       b.created_at, b.updated_at
                FROM bids b
                JOIN users u ON b.buyer_id = u.user_id
                WHERE b.product_id = %s
                ORDER BY b.created_at DESC
                """,
                (product_id,)
            )
            bids = cursor.fetchall()

        return success_response({"bids": bids}, "Product bids retrieved successfully")

    except Exception:
        return error_response("Unable to retrieve product bids", 500)
    finally:
        conn.close()


# 3. GET MY BIDS
@bidding_bp.route("/api/bids/my", methods=["GET"])
@role_required("buyer")
def get_my_bids():
    buyer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT b.bid_id, b.product_id, p.crop_name,
                       b.bid_amount, b.quantity, b.status,
                       b.created_at, b.updated_at
                FROM bids b
                JOIN products p ON b.product_id = p.product_id
                WHERE b.buyer_id = %s
                ORDER BY b.created_at DESC
                """,
                (buyer_id,)
            )
            bids = cursor.fetchall()

        return success_response({"bids": bids}, "Your bids retrieved successfully")

    except Exception:
        return error_response("Unable to retrieve your bids", 500)
    finally:
        conn.close()


# 4. UPDATE BID
@bidding_bp.route("/api/bids/<int:bid_id>", methods=["PUT"])
@role_required("buyer")
def update_bid(bid_id):
    data = request.get_json(silent=True) or {}

    bid_amount = parse_positive_decimal(data.get("bid_amount"))
    quantity = parse_positive_decimal(data.get("quantity"))

    if bid_amount is None or quantity is None:
        return error_response("Valid positive bid_amount and quantity are required", 400)

    buyer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT b.bid_id, b.product_id, b.bid_amount,
                       b.quantity, b.status,
                       p.minimum_price, p.quantity AS available_quantity,
                       p.status AS product_status
                FROM bids b
                JOIN products p ON b.product_id = p.product_id
                WHERE b.bid_id = %s AND b.buyer_id = %s
                FOR UPDATE
                """,
                (bid_id, buyer_id)
            )
            bid = cursor.fetchone()

            if not bid:
                conn.rollback()
                return error_response("Bid not found or not owned by you", 404)

            if bid["status"] != "active" or bid["product_status"] != "open":
                conn.rollback()
                return error_response("This bid can no longer be updated", 400)

            if bid_amount < Decimal(str(bid["minimum_price"])):
                conn.rollback()
                return error_response("Bid amount is below the minimum price", 400)

            if quantity > Decimal(str(bid["available_quantity"])):
                conn.rollback()
                return error_response("Bid quantity exceeds available product quantity", 400)

            cursor.execute(
                """
                INSERT INTO bid_history
                (bid_id, old_amount, new_amount, old_quantity, new_quantity)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    bid_id,
                    bid["bid_amount"],
                    bid_amount,
                    bid["quantity"],
                    quantity
                )
            )

            cursor.execute(
                """
                UPDATE bids
                SET bid_amount = %s, quantity = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE bid_id = %s
                """,
                (bid_amount, quantity, bid_id)
            )

        conn.commit()
        return success_response(
            {
                "bid_id": bid_id,
                "bid_amount": str(bid_amount),
                "quantity": str(quantity),
                "status": "active"
            },
            "Bid updated successfully"
        )

    except Exception:
        conn.rollback()
        return error_response("Unable to update bid", 500)
    finally:
        conn.close()


# 5. WITHDRAW BID
@bidding_bp.route("/api/bids/<int:bid_id>/withdraw", methods=["PATCH"])
@role_required("buyer")
def withdraw_bid(bid_id):
    buyer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT b.bid_id, b.status, p.status AS product_status
                FROM bids b
                JOIN products p ON b.product_id = p.product_id
                WHERE b.bid_id = %s AND b.buyer_id = %s
                FOR UPDATE
                """,
                (bid_id, buyer_id)
            )
            bid = cursor.fetchone()

            if not bid:
                conn.rollback()
                return error_response("Bid not found or not owned by you", 404)

            if bid["status"] != "active":
                conn.rollback()
                return error_response("Only active bids can be withdrawn", 400)

            cursor.execute(
                """
                UPDATE bids
                SET status = 'withdrawn',
                    updated_at = CURRENT_TIMESTAMP
                WHERE bid_id = %s
                """,
                (bid_id,)
            )

        conn.commit()
        return success_response(
            {"bid_id": bid_id, "status": "withdrawn"},
            "Bid withdrawn successfully"
        )

    except Exception:
        conn.rollback()
        return error_response("Unable to withdraw bid", 500)
    finally:
        conn.close()


# 6. ACCEPT BID AND CREATE TRANSACTION
@bidding_bp.route("/api/bids/<int:bid_id>/accept", methods=["POST"])
@role_required("farmer")
def accept_bid(bid_id):
    farmer_id = session["user_id"]
    conn = get_db_connection()

    try:
        with conn.cursor() as cursor:
            # Lock the product first to prevent two bids being accepted.
            cursor.execute(
                """
                SELECT p.product_id, p.farmer_id, p.status
                FROM products p
                JOIN bids b ON b.product_id = p.product_id
                WHERE b.bid_id = %s
                FOR UPDATE
                """,
                (bid_id,)
            )
            product = cursor.fetchone()

            if not product:
                conn.rollback()
                return error_response("Bid or product not found", 404)

            if product["farmer_id"] != farmer_id:
                conn.rollback()
                return error_response("You do not own this product listing", 403)

            if product["status"] != "open":
                conn.rollback()
                return error_response("Product is no longer open", 400)

            cursor.execute(
                """
                SELECT bid_id, product_id, buyer_id,
                       bid_amount, quantity, status
                FROM bids
                WHERE bid_id = %s
                FOR UPDATE
                """,
                (bid_id,)
            )
            bid = cursor.fetchone()

            if not bid or bid["status"] != "active":
                conn.rollback()
                return error_response("Only active bids can be accepted", 400)

            total_amount = (
                Decimal(str(bid["bid_amount"])) *
                Decimal(str(bid["quantity"]))
            )

            # Accept selected bid.
            cursor.execute(
                """
                UPDATE bids
                SET status = 'accepted',
                    updated_at = CURRENT_TIMESTAMP
                WHERE bid_id = %s
                """,
                (bid_id,)
            )

            # Reject all other active bids for this product.
            cursor.execute(
                """
                UPDATE bids
                SET status = 'rejected',
                    updated_at = CURRENT_TIMESTAMP
                WHERE product_id = %s
                  AND bid_id != %s
                  AND status = 'active'
                """,
                (bid["product_id"], bid_id)
            )

            # Close the product listing.
            cursor.execute(
                """
                UPDATE products
                SET status = 'closed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE product_id = %s
                """,
                (bid["product_id"],)
            )

            # Create sale transaction.
            cursor.execute(
                """
                INSERT INTO transactions
                (
                    product_id, bid_id, farmer_id, buyer_id,
                    quantity, price_per_unit, total_amount,
                    payment_status, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending', 'confirmed')
                """,
                (
                    bid["product_id"],
                    bid_id,
                    farmer_id,
                    bid["buyer_id"],
                    bid["quantity"],
                    bid["bid_amount"],
                    total_amount
                )
            )

            transaction_id = cursor.lastrowid

        # All changes succeed together or roll back together.
        conn.commit()

        return success_response(
            {
                "transaction_id": transaction_id,
                "product_id": bid["product_id"],
                "bid_id": bid_id,
                "status": "confirmed"
            },
            "Bid accepted and transaction created successfully",
            201
        )

    except Exception:
        conn.rollback()
        return error_response("Unable to accept bid", 500)
    finally:
        conn.close()
