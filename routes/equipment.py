from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, current_app, request, session

from api_responses import error_response, success_response
from database import get_db_connection
from routes.decorators import login_required, role_required


equipment_bp = Blueprint("equipment", __name__, url_prefix="/api/equipment")
MAX_PRICE = Decimal("9999999999.99")
MAX_ORDER_TOTAL = Decimal("999999999999.99")
CENT = Decimal("0.01")


def _non_negative_integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _decimal_value(value, field, maximum):
    if isinstance(value, bool) or value is None:
        return None, f"{field} must be a valid number"
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None, f"{field} must be a valid number"
    if not parsed.is_finite() or parsed < 0 or parsed > maximum:
        return None, f"{field} must be between 0 and {maximum}"
    if parsed.as_tuple().exponent < -2:
        return None, f"{field} can have at most two decimal places"
    return parsed, None


def validate_equipment_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        return None, "name is required"
    name = name.strip()
    if len(name) > 150:
        return None, "name must be 150 characters or fewer"

    price, error = _decimal_value(payload.get("price"), "price", MAX_PRICE)
    if error:
        return None, error

    stock = payload.get("stock_quantity", 0)
    if not _non_negative_integer(stock):
        return None, "stock_quantity must be a non-negative integer"

    discount, error = _decimal_value(
        payload.get("discount_percent", 0), "discount_percent", Decimal("100")
    )
    if error:
        return None, error

    points = payload.get("points_required", 0)
    if not _non_negative_integer(points):
        return None, "points_required must be a non-negative integer"

    cleaned = {"name": name, "price": price, "stock_quantity": stock,
               "discount_percent": discount, "points_required": points}
    limits = {
        "description": None,
        "category": 100,
        "image_path": 255,
        "sponsor_name": 150,
    }
    for field, limit in limits.items():
        value = payload.get(field)
        if value is not None and not isinstance(value, str):
            return None, f"{field} must be text"
        if value is not None and limit is not None and len(value) > limit:
            return None, f"{field} must be {limit} characters or fewer"
        cleaned[field] = value.strip() if isinstance(value, str) else None

    status = payload.get("status")
    if status is None:
        status = "available" if stock > 0 else "unavailable"
    if not isinstance(status, str) or status not in {"available", "unavailable"}:
        return None, "status must be available or unavailable"
    if status == "available" and stock == 0:
        return None, "equipment with no stock cannot be available"
    cleaned["status"] = status
    return cleaned, None


def _equipment_json(row):
    return {
        "equipment_id": row["equipment_id"],
        "name": row["name"],
        "description": row["description"],
        "category": row["category"],
        "price": str(row["price"]),
        "stock_quantity": row["stock_quantity"],
        "image_path": row["image_path"],
        "sponsor_name": row["sponsor_name"],
        "discount_percent": str(row["discount_percent"]),
        "points_required": row["points_required"],
        "status": row["status"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }


@equipment_bp.route("", methods=["GET"])
def list_equipment():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT equipment_id, name, description, category, price,
                          stock_quantity, image_path, sponsor_name,
                          discount_percent, points_required, status, created_at
                   FROM equipment
                   ORDER BY created_at DESC, equipment_id DESC"""
            )
            rows = cursor.fetchall()
        return success_response(
            data=[_equipment_json(row) for row in rows],
            message="Equipment retrieved successfully",
        )
    except Exception:
        current_app.logger.exception("Equipment listing failed")
        return error_response("Unable to retrieve equipment", 500)
    finally:
        if connection is not None:
            connection.close()


@equipment_bp.route("/<int:equipment_id>", methods=["GET"])
def get_equipment(equipment_id):
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT equipment_id, name, description, category, price,
                          stock_quantity, image_path, sponsor_name,
                          discount_percent, points_required, status, created_at
                   FROM equipment WHERE equipment_id = %s""",
                (equipment_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return error_response("Equipment not found", 404)
        return success_response(
            data=_equipment_json(row), message="Equipment retrieved successfully"
        )
    except Exception:
        current_app.logger.exception("Equipment detail lookup failed")
        return error_response("Unable to retrieve equipment", 500)
    finally:
        if connection is not None:
            connection.close()


@equipment_bp.route("", methods=["POST"])
@role_required("admin")
def create_equipment():
    data, error = validate_equipment_payload(request.get_json(silent=True))
    if error:
        return error_response(error, 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO equipment (
                       name, description, category, price, stock_quantity,
                       image_path, sponsor_name, discount_percent,
                       points_required, status
                   ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (data["name"], data["description"], data["category"],
                 data["price"], data["stock_quantity"], data["image_path"],
                 data["sponsor_name"], data["discount_percent"],
                 data["points_required"], data["status"]),
            )
            equipment_id = cursor.lastrowid
        connection.commit()
        return success_response(
            data={"equipment_id": equipment_id},
            message="Equipment created successfully",
            status_code=201,
        )
    except Exception:
        if connection is not None:
            connection.rollback()
        current_app.logger.exception("Equipment creation failed")
        return error_response("Unable to create equipment", 500)
    finally:
        if connection is not None:
            connection.close()


@equipment_bp.route("/orders", methods=["POST"])
@login_required
def create_equipment_order():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 400)
    equipment_id = payload.get("equipment_id")
    quantity = payload.get("quantity")
    if not isinstance(equipment_id, int) or isinstance(equipment_id, bool) or equipment_id <= 0:
        return error_response("equipment_id must be a positive integer", 400)
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        return error_response("quantity must be a positive integer", 400)

    connection = None
    try:
        connection = get_db_connection()
        connection.begin()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT equipment_id, price, stock_quantity,
                          discount_percent, status
                   FROM equipment WHERE equipment_id = %s FOR UPDATE""",
                (equipment_id,),
            )
            item = cursor.fetchone()
            if item is None:
                connection.rollback()
                return error_response("Equipment not found", 404)
            if item["status"] != "available" or item["stock_quantity"] < quantity:
                connection.rollback()
                return error_response("Requested equipment is unavailable", 409)

            price = Decimal(item["price"])
            discount_percent = Decimal(item["discount_percent"])
            unit_discount = (price * discount_percent / Decimal("100")).quantize(
                CENT, rounding=ROUND_HALF_UP
            )
            total_discount = unit_discount * quantity
            total_amount = (price - unit_discount) * quantity
            if total_discount > MAX_PRICE or total_amount > MAX_ORDER_TOTAL:
                connection.rollback()
                return error_response("Order total is too large", 400)
            remaining_stock = item["stock_quantity"] - quantity
            new_status = "unavailable" if remaining_stock == 0 else "available"

            cursor.execute(
                """INSERT INTO equipment_orders (
                       buyer_id, equipment_id, quantity, unit_price,
                       discount_amount, total_amount
                   ) VALUES (%s, %s, %s, %s, %s, %s)""",
                (session["user_id"], equipment_id, quantity, price,
                 total_discount, total_amount),
            )
            order_id = cursor.lastrowid
            cursor.execute(
                "UPDATE equipment SET stock_quantity = %s, status = %s WHERE equipment_id = %s",
                (remaining_stock, new_status, equipment_id),
            )
        connection.commit()
        return success_response(
            data={
                "equipment_order_id": order_id,
                "equipment_id": equipment_id,
                "quantity": quantity,
                "unit_price": str(price),
                "discount_amount": str(total_discount),
                "total_amount": str(total_amount),
                "status": "pending",
            },
            message="Equipment order placed successfully",
            status_code=201,
        )
    except Exception:
        if connection is not None:
            connection.rollback()
        current_app.logger.exception("Equipment order failed")
        return error_response("Unable to place equipment order", 500)
    finally:
        if connection is not None:
            connection.close()


@equipment_bp.route("/orders", methods=["GET"])
@login_required
def list_equipment_orders():
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT eo.equipment_order_id, eo.buyer_id,
                          eo.equipment_id, e.name AS equipment_name,
                          eo.quantity, eo.unit_price, eo.discount_amount,
                          eo.total_amount, eo.status, eo.created_at
                   FROM equipment_orders AS eo
                   JOIN equipment AS e ON e.equipment_id = eo.equipment_id
                   WHERE eo.buyer_id = %s
                   ORDER BY eo.created_at DESC, eo.equipment_order_id DESC""",
                (session["user_id"],),
            )
            rows = cursor.fetchall()
        orders = [
            {
                "equipment_order_id": row["equipment_order_id"],
                "buyer_id": row["buyer_id"],
                "equipment_id": row["equipment_id"],
                "equipment_name": row["equipment_name"],
                "quantity": row["quantity"],
                "unit_price": str(row["unit_price"]),
                "discount_amount": str(row["discount_amount"]),
                "total_amount": str(row["total_amount"]),
                "status": row["status"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            }
            for row in rows
        ]
        return success_response(
            data={"orders": orders}, message="Equipment orders retrieved successfully"
        )
    except Exception:
        current_app.logger.exception("Equipment order history lookup failed")
        return error_response("Unable to retrieve equipment orders", 500)
    finally:
        if connection is not None:
            connection.close()
