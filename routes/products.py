
import os
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, session, current_app
from werkzeug.utils import secure_filename

from database import get_db_connection
from routes.decorators import role_required
from api_responses import success_response, error_response


products_bp = Blueprint("products", __name__)

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_image(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS
    )


@products_bp.route("/api/products", methods=["POST"])
@role_required("farmer")
def create_product():
    data = request.form

    required_fields = [
        "crop_name",
        "quantity",
        "unit",
        "expected_price",
        "minimum_price",
    ]

    for field in required_fields:
        if not data.get(field):
            return error_response(
                message=f"{field} is required",
                status_code=400,
            )

    try:
        quantity = Decimal(data["quantity"])
        expected_price = Decimal(data["expected_price"])
        minimum_price = Decimal(data["minimum_price"])

        if quantity <= 0:
            return error_response("Quantity must be greater than zero")

        if expected_price <= 0 or minimum_price <= 0:
            return error_response("Prices must be greater than zero")

        if expected_price < minimum_price:
            return error_response(
                "Expected price must be greater than or equal to minimum price"
            )

    except (InvalidOperation, ValueError):
        return error_response("Invalid quantity or price")

    harvest_date = data.get("harvest_date") or None

    if harvest_date:
        try:
            datetime.strptime(harvest_date, "%Y-%m-%d")
        except ValueError:
            return error_response("Harvest date must use YYYY-MM-DD format")

    image_path = None
    image = request.files.get("image")

    if image and image.filename:
        if not allowed_image(image.filename):
            return error_response(
                "Only PNG, JPG, JPEG and WEBP images are allowed"
            )

        upload_folder = os.path.join(
            current_app.root_path, "uploads", "products"
        )
        os.makedirs(upload_folder, exist_ok=True)

        original_name = secure_filename(image.filename)
        extension = original_name.rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{extension}"

        image.save(os.path.join(upload_folder, unique_name))
        image_path = f"uploads/products/{unique_name}"

    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO products (
                    farmer_id,
                    crop_name,
                    description,
                    quantity,
                    unit,
                    quality_grade,
                    expected_price,
                    minimum_price,
                    harvest_date,
                    location,
                    image_path,
                    status
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, 'open'
                )
                """,
                (
                    session["user_id"],
                    data["crop_name"].strip(),
                    data.get("description"),
                    quantity,
                    data["unit"].strip(),
                    data.get("quality_grade"),
                    expected_price,
                    minimum_price,
                    harvest_date,
                    data.get("location"),
                    image_path,
                ),
            )

            product_id = cursor.lastrowid

        conn.commit()

        return success_response(
            data={"product_id": product_id},
            message="Product listed successfully",
            status_code=201,
        )

    except Exception:
        if conn:
            conn.rollback()

        current_app.logger.exception("Product creation failed")
        return error_response(
            "Unable to create product",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()


@products_bp.route("/api/products", methods=["GET"])
def get_products():
    filters = []
    values = []

    crop_name = request.args.get("crop_name")
    district = request.args.get("district")
    state = request.args.get("state")
    quality_grade = request.args.get("quality_grade")
    status = request.args.get("status", "open")

    if crop_name:
        filters.append("p.crop_name LIKE %s")
        values.append(f"%{crop_name.strip()}%")

    if district:
        filters.append("u.district = %s")
        values.append(district.strip())

    if state:
        filters.append("u.state = %s")
        values.append(state.strip())

    if quality_grade:
        filters.append("p.quality_grade = %s")
        values.append(quality_grade.strip())

    if status:
        filters.append("p.status = %s")
        values.append(status.strip())

    query = """
        SELECT
            p.product_id,
            p.farmer_id,
            u.full_name AS farmer_name,
            p.crop_name,
            p.description,
            p.quantity,
            p.unit,
            p.quality_grade,
            p.expected_price,
            p.minimum_price,
            p.harvest_date,
            p.location,
            p.image_path,
            p.status,
            p.created_at
        FROM products p
        JOIN users u ON p.farmer_id = u.user_id
    """

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY p.created_at DESC"

    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(query, values)
            products = cursor.fetchall()

        for product in products:
            if product.get("created_at"):
                product["created_at"] = product["created_at"].isoformat()

            if product.get("harvest_date"):
                product["harvest_date"] = product["harvest_date"].isoformat()

            for field in ("quantity", "expected_price", "minimum_price"):
                if product.get(field) is not None:
                    product[field] = float(product[field])

        return success_response(
            data={"products": products},
            message="Products retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Product retrieval failed")
        return error_response(
            "Unable to retrieve products",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()


# NEW: Retrieve only the logged-in farmer's products
@products_bp.route("/api/products/my", methods=["GET"])
@role_required("farmer")
def get_my_products():
    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    product_id,
                    farmer_id,
                    crop_name,
                    description,
                    quantity,
                    unit,
                    quality_grade,
                    expected_price,
                    minimum_price,
                    harvest_date,
                    location,
                    image_path,
                    status,
                    created_at
                FROM products
                WHERE farmer_id = %s
                ORDER BY created_at DESC
                """,
                (session["user_id"],),
            )

            products = cursor.fetchall()

        for product in products:
            for field in ("quantity", "expected_price", "minimum_price"):
                if product.get(field) is not None:
                    product[field] = float(product[field])

            for field in ("harvest_date", "created_at"):
                if product.get(field):
                    product[field] = product[field].isoformat()

        return success_response(
            data={"products": products},
            message="Your products retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Farmer products retrieval failed")
        return error_response(
            "Unable to retrieve your products",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()


@products_bp.route("/api/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    p.product_id,
                    p.farmer_id,
                    u.full_name AS farmer_name,
                    p.crop_name,
                    p.description,
                    p.quantity,
                    p.unit,
                    p.quality_grade,
                    p.expected_price,
                    p.minimum_price,
                    p.harvest_date,
                    p.location,
                    p.image_path,
                    p.status,
                    p.created_at
                FROM products p
                JOIN users u ON p.farmer_id = u.user_id
                WHERE p.product_id = %s
                """,
                (product_id,),
            )

            product = cursor.fetchone()

        if not product:
            return error_response(
                "Product not found",
                status_code=404,
            )

        for field in ("quantity", "expected_price", "minimum_price"):
            if product.get(field) is not None:
                product[field] = float(product[field])

        for field in ("harvest_date", "created_at"):
            if product.get(field):
                product[field] = product[field].isoformat()

        return success_response(
            data={"product": product},
            message="Product retrieved successfully",
        )

    except Exception:
        current_app.logger.exception("Product details retrieval failed")
        return error_response(
            "Unable to retrieve product",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()


@products_bp.route("/api/products/<int:product_id>", methods=["PUT"])
@role_required("farmer")
def update_product(product_id):
    data = request.get_json(silent=True)

    if not data:
        return error_response("JSON request body is required")

    allowed_fields = {
        "crop_name",
        "description",
        "quantity",
        "unit",
        "quality_grade",
        "expected_price",
        "minimum_price",
        "harvest_date",
        "location",
    }

    updates = {
        key: value
        for key, value in data.items()
        if key in allowed_fields
    }

    if not updates:
        return error_response("No valid fields provided")

    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT farmer_id, status, quantity,
                       expected_price, minimum_price
                FROM products
                WHERE product_id = %s
                """,
                (product_id,),
            )

            product = cursor.fetchone()

            if not product:
                return error_response("Product not found", 404)

            if product["farmer_id"] != session["user_id"]:
                return error_response("You cannot update this product", 403)

            if product["status"] != "open":
                return error_response(
                    "Only open products can be updated"
                )

            for field in ("crop_name", "unit"):
                if field in updates:
                    if not isinstance(updates[field], str) or not updates[field].strip():
                        return error_response(f"{field} cannot be empty")

                    updates[field] = updates[field].strip()

            for field in ("quantity", "expected_price", "minimum_price"):
                if field in updates:
                    try:
                        updates[field] = Decimal(str(updates[field]))
                    except (InvalidOperation, ValueError):
                        return error_response(f"Invalid {field}")

            quantity = Decimal(str(updates.get("quantity", product["quantity"])))
            expected_price = Decimal(str(updates.get("expected_price", product["expected_price"])))
            minimum_price = Decimal(str(updates.get("minimum_price", product["minimum_price"])))

            if quantity <= 0:
                return error_response("Quantity must be greater than zero")

            if expected_price <= 0 or minimum_price <= 0:
                return error_response("Prices must be greater than zero")

            if expected_price < minimum_price:
                return error_response(
                    "Expected price must be greater than or equal to minimum price"
                )

            if "harvest_date" in updates and updates["harvest_date"]:
                try:
                    datetime.strptime(updates["harvest_date"], "%Y-%m-%d")
                except (ValueError, TypeError):
                    return error_response(
                        "Harvest date must use YYYY-MM-DD format"
                    )

            set_clause = ", ".join(
                f"{field} = %s" for field in updates
            )
            values = list(updates.values())
            values.append(product_id)

            cursor.execute(
                f"""
                UPDATE products
                SET {set_clause}
                WHERE product_id = %s
                """,
                values,
            )

        conn.commit()

        return success_response(
            data={"product_id": product_id},
            message="Product updated successfully",
        )

    except Exception:
        if conn:
            conn.rollback()

        current_app.logger.exception("Product update failed")
        return error_response(
            "Unable to update product",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()


@products_bp.route("/api/products/<int:product_id>", methods=["DELETE"])
@role_required("farmer")
def delete_product(product_id):
    conn = None

    try:
        conn = get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT farmer_id, status
                FROM products
                WHERE product_id = %s
                """,
                (product_id,),
            )

            product = cursor.fetchone()

            if not product:
                return error_response("Product not found", 404)

            if product["farmer_id"] != session["user_id"]:
                return error_response(
                    "You cannot cancel this product",
                    403,
                )

            if product["status"] != "open":
                return error_response(
                    "Only open products can be cancelled",
                )

            cursor.execute(
                """
                UPDATE products
                SET status = 'cancelled'
                WHERE product_id = %s
                """,
                (product_id,),
            )

        conn.commit()

        return success_response(
            data={"product_id": product_id},
            message="Product listing cancelled successfully",
        )

    except Exception:
        if conn:
            conn.rollback()

        current_app.logger.exception("Product cancellation failed")
        return error_response(
            "Unable to cancel product",
            status_code=500,
        )

    finally:
        if conn:
            conn.close()
