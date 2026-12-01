
from flask import Blueprint, request
from database import get_db_connection
from api_responses import success_response, error_response
from routes.decorators import role_required

market_prices_bp = Blueprint("market_prices", __name__)


# GET MARKET PRICES
@market_prices_bp.route("/api/market-prices", methods=["GET"])
def get_market_prices():

    crop_name = request.args.get("crop_name", "").strip()
    district = request.args.get("district", "").strip()
    state = request.args.get("state", "").strip()
    market_name = request.args.get("market_name", "").strip()

    try:
        limit = int(request.args.get("limit", 50))

        if limit < 1 or limit > 100:
            return error_response("Limit must be between 1 and 100")

    except ValueError:
        return error_response("Invalid limit value")

    query = """
        SELECT
            market_price_id, crop_name, district, state,
            market_name, min_price, max_price, modal_price,
            price_unit, recorded_date, created_at, source
        FROM market_prices
        WHERE 1 = 1
    """

    params = []

    if crop_name:
        query += " AND crop_name LIKE %s"
        params.append(f"%{crop_name}%")

    if district:
        query += " AND district LIKE %s"
        params.append(f"%{district}%")

    if state:
        query += " AND state LIKE %s"
        params.append(f"%{state}%")

    if market_name:
        query += " AND market_name LIKE %s"
        params.append(f"%{market_name}%")

    query += " ORDER BY recorded_date DESC, market_price_id DESC LIMIT %s"
    params.append(limit)

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            prices = cur.fetchall()

        return success_response(
            data={"market_prices": prices},
            message="Market prices retrieved successfully"
        )

    except Exception:
        return error_response("Failed to retrieve market prices", 500)

    finally:
        conn.close()


# ADD MARKET PRICE (ADMIN ONLY)
@market_prices_bp.route("/api/market-prices", methods=["POST"])
@role_required("admin")
def add_market_price():

    data = request.get_json(silent=True) or {}

    crop_name = str(data.get("crop_name", "")).strip()
    district = str(data.get("district", "")).strip()
    state = str(data.get("state", "")).strip()
    market_name = str(data.get("market_name", "")).strip()
    price_unit = str(data.get("price_unit", "quintal")).strip()
    source = str(data.get("source", "")).strip()
    recorded_date = str(data.get("recorded_date", "")).strip()

    if not crop_name or not market_name or not recorded_date:
        return error_response(
            "Crop name, market name and recorded date are required"
        )

    try:
        min_price = float(data.get("min_price"))
        max_price = float(data.get("max_price"))
        modal_price = float(data.get("modal_price"))

        if min_price < 0 or max_price < 0 or modal_price < 0:
            return error_response("Prices cannot be negative")

        if min_price > max_price:
            return error_response("Minimum price cannot exceed maximum price")

        if not min_price <= modal_price <= max_price:
            return error_response(
                "Modal price must be between minimum and maximum price"
            )

    except (TypeError, ValueError):
        return error_response("Enter valid minimum, maximum and modal prices")

    if len(crop_name) > 100 or len(market_name) > 150:
        return error_response("Crop name or market name is too long")

    if len(district) > 100 or len(state) > 100:
        return error_response("District or state is too long")

    if len(price_unit) > 20 or len(source) > 255:
        return error_response("Price unit or source is too long")

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO market_prices (
                    crop_name, district, state, market_name,
                    min_price, max_price, modal_price,
                    price_unit, recorded_date, source
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    crop_name,
                    district or None,
                    state or None,
                    market_name,
                    min_price,
                    max_price,
                    modal_price,
                    price_unit or "quintal",
                    recorded_date,
                    source or None
                )
            )

            conn.commit()
            new_id = cur.lastrowid

        return success_response(
            data={"market_price_id": new_id},
            message="Market price added successfully"
        )

    except Exception:
        conn.rollback()
        return error_response("Failed to add market price", 500)

    finally:
        conn.close()
