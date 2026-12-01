
from decimal import Decimal

from flask import Blueprint, request, session, current_app

from database import get_db_connection
from routes.decorators import role_required
from api_responses import success_response, error_response


equipment_bp = Blueprint("equipment", __name__)


def convert_order_values(orders):
    """Convert database Decimal and datetime values into JSON-friendly values."""
    for order in orders:
        for field in ("price", "discount_percent", "unit_price",
                      "discount_amount", "total_amount"):
            if field in order and order[field] is not None:
                order[field] = float(order[field])

        if order.get("created_at") is not None:
            order["created_at"] = str(order["created_at"])

    return orders


# --------------------------------------------------
# GET ALL AVAILABLE EQUIPMENT
# --------------------------------------------------

@equipment_bp.route("/api/equipment", methods=["GET"])
def get_equipment():
    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    equipment_id,
                    name,
                    description,
                    category,
                    price,
                    stock_quantity,
                    image_path,
                    sponsor_name,
                    discount_percent,
                    points_required,
                    status
                FROM equipment
                ORDER BY created_at DESC
            """)

            equipment = cursor.fetchall()

        convert_order_values(equipment)

        return success_response(
            data=equipment,
            message="Equipment retrieved successfully"
        )

    except Exception:
        current_app.logger.exception("Equipment retrieval failed")
        return error_response(
            "Unable to retrieve equipment",
            status_code=500
        )

    finally:
        if conn:
            conn.close()


# --------------------------------------------------
# PLACE EQUIPMENT ORDER - FARMER
# --------------------------------------------------

@equipment_bp.route("/api/equipment/orders", methods=["POST"])
@role_required("farmer")
def place_equipment_order():
    conn = None

    try:
        data = request.get_json(silent=True) or {}

        try:
            equipment_id = int(data.get("equipment_id"))
            quantity = int(data.get("quantity"))
        except (TypeError, ValueError):
            return error_response(
                "Invalid equipment ID or quantity",
                status_code=400
            )

        if equipment_id <= 0 or quantity <= 0:
            return error_response(
                "Equipment ID and quantity must be positive",
                status_code=400
            )

        farmer_id = session["user_id"]

        conn = get_db_connection()
        conn.begin()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    equipment_id,
                    name,
                    price,
                    stock_quantity,
                    discount_percent,
                    status
                FROM equipment
                WHERE equipment_id = %s
                FOR UPDATE
            """, (equipment_id,))

            item = cursor.fetchone()

            if not item:
                conn.rollback()
                return error_response(
                    "Equipment not found",
                    status_code=404
                )

            if item["status"] != "available":
                conn.rollback()
                return error_response(
                    "This equipment is currently unavailable",
                    status_code=400
                )

            if quantity > item["stock_quantity"]:
                conn.rollback()
                return error_response(
                    "Requested quantity exceeds available stock",
                    status_code=400
                )

            unit_price = Decimal(str(item["price"]))
            discount_percent = Decimal(
                str(item["discount_percent"] or 0)
            )

            subtotal = unit_price * quantity

            discount_amount = (
                subtotal * discount_percent / Decimal("100")
            ).quantize(Decimal("0.01"))

            total_amount = subtotal - discount_amount

            cursor.execute("""
                INSERT INTO equipment_orders (
                    buyer_id,
                    equipment_id,
                    quantity,
                    unit_price,
                    discount_amount,
                    total_amount,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'pending')
            """, (
                farmer_id,
                equipment_id,
                quantity,
                unit_price,
                discount_amount,
                total_amount
            ))

            order_id = cursor.lastrowid

            new_stock = item["stock_quantity"] - quantity
            new_status = "available" if new_stock > 0 else "unavailable"

            cursor.execute("""
                UPDATE equipment
                SET stock_quantity = %s,
                    status = %s
                WHERE equipment_id = %s
            """, (new_stock, new_status, equipment_id))

        conn.commit()

        return success_response(
            data={
                "equipment_order_id": order_id,
                "equipment_id": equipment_id,
                "quantity": quantity,
                "total_amount": float(total_amount),
                "status": "pending"
            },
            message="Equipment order placed successfully"
        )

    except Exception:
        if conn:
            conn.rollback()

        current_app.logger.exception("Equipment order failed")

        return error_response(
            "Unable to place equipment order",
            status_code=500
        )

    finally:
        if conn:
            conn.close()


# --------------------------------------------------
# GET FARMER'S OWN EQUIPMENT ORDERS
# --------------------------------------------------

@equipment_bp.route("/api/equipment/orders/my", methods=["GET"])
@role_required("farmer")
def get_my_equipment_orders():
    conn = None

    try:
        farmer_id = session["user_id"]
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    eo.equipment_order_id,
                    eo.equipment_id,
                    e.name AS equipment_name,
                    eo.quantity,
                    eo.unit_price,
                    eo.discount_amount,
                    eo.total_amount,
                    eo.status,
                    eo.created_at
                FROM equipment_orders eo
                JOIN equipment e
                    ON eo.equipment_id = e.equipment_id
                WHERE eo.buyer_id = %s
                ORDER BY eo.created_at DESC
            """, (farmer_id,))

            orders = cursor.fetchall()

        convert_order_values(orders)

        return success_response(
            data={"orders": orders},
            message="Equipment orders retrieved successfully"
        )

    except Exception:
        current_app.logger.exception(
            "Farmer equipment orders retrieval failed"
        )
        return error_response(
            "Unable to retrieve equipment orders",
            status_code=500
        )

    finally:
        if conn:
            conn.close()


# --------------------------------------------------
# ADMIN: GET ALL FARMER EQUIPMENT ORDERS
# --------------------------------------------------

@equipment_bp.route("/api/admin/equipment-orders", methods=["GET"])
@role_required("admin")
def get_all_equipment_orders():
    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    eo.equipment_order_id,
                    eo.equipment_id,
                    e.name AS equipment_name,
                    eo.buyer_id AS farmer_id,
                    u.full_name AS farmer_name,
                    u.email AS farmer_email,
                    u.phone AS farmer_phone,
                    u.address AS delivery_address,
                    eo.quantity,
                    eo.unit_price,
                    eo.discount_amount,
                    eo.total_amount,
                    eo.status,
                    eo.created_at
                FROM equipment_orders eo
                JOIN equipment e
                    ON eo.equipment_id = e.equipment_id
                JOIN users u
                    ON eo.buyer_id = u.user_id
                ORDER BY eo.created_at DESC
            """)

            orders = cursor.fetchall()

        convert_order_values(orders)

        return success_response(
            data={"orders": orders},
            message="All equipment orders retrieved successfully"
        )

    except Exception:
        current_app.logger.exception(
            "Admin equipment orders retrieval failed"
        )
        return error_response(
            "Unable to retrieve equipment orders",
            status_code=500
        )

    finally:
        if conn:
            conn.close()


# --------------------------------------------------
# ADMIN: UPDATE EQUIPMENT ORDER STATUS
# --------------------------------------------------

@equipment_bp.route(
    "/api/admin/equipment-orders/<int:order_id>/status",
    methods=["PUT"]
)
@role_required("admin")
def update_equipment_order_status(order_id):
    conn = None

    try:
        data = request.get_json(silent=True) or {}
        new_status = data.get("status")

        allowed_statuses = {"confirmed", "shipped", "delivered"}

        if new_status not in allowed_statuses:
            return error_response(
                "Invalid order status",
                status_code=400
            )

        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT equipment_order_id
                FROM equipment_orders
                WHERE equipment_order_id = %s
                FOR UPDATE
            """, (order_id,))

            order = cursor.fetchone()

            if not order:
                return error_response(
                    "Order not found",
                    status_code=404
                )

            cursor.execute("""
                UPDATE equipment_orders
                SET status = %s
                WHERE equipment_order_id = %s
            """, (new_status, order_id))

        conn.commit()

        return success_response(
            data={
                "equipment_order_id": order_id,
                "status": new_status
            },
            message="Order status updated successfully"
        )

    except Exception:
        if conn:
            conn.rollback()

        current_app.logger.exception(
            "Admin equipment order status update failed"
        )
        return error_response(
            "Unable to update order status",
            status_code=500
        )

    finally:
        if conn:
            conn.close()
