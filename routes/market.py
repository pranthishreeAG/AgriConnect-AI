from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, request, session

from api_responses import error_response, success_response
from database import get_db_connection
from routes.decorators import login_required
from services.market_service import (
    estimate_linear_trend,
    fetch_market_prices,
    latest_price_per_market,
    serialize_market_price,
)


market_bp = Blueprint("market", __name__, url_prefix="/api/market")
MAX_LIMIT = 500


def _clean_query(value, field, max_length=100):
    if value is None or value == "":
        return None, None
    if not isinstance(value, str):
        return None, f"{field} must be text"
    value = value.strip()
    if len(value) > max_length:
        return None, f"{field} must be {max_length} characters or fewer"
    return value or None, None


def _limit_value(value):
    if value is None:
        return 100
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return None
    return limit if 1 <= limit <= MAX_LIMIT else None


def _valid_quantity(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        quantity = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not quantity.is_finite() or quantity <= 0:
        return None
    return quantity


@market_bp.route("/prices", methods=["GET"])
def market_prices():
    filters = {}
    for key, max_length in (("crop_name", 100), ("district", 100), ("state", 100)):
        filters[key], error = _clean_query(request.args.get(key), key, max_length)
        if error:
            return error_response(error, 400)

    date_value = request.args.get("recorded_date")
    if date_value:
        try:
            filters["recorded_date"] = date.fromisoformat(date_value).isoformat()
        except ValueError:
            return error_response("recorded_date must use YYYY-MM-DD format", 400)

    limit = _limit_value(request.args.get("limit"))
    if limit is None:
        return error_response("limit must be between 1 and 500", 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            rows = fetch_market_prices(cursor, limit=limit, **filters)
        return success_response(
            data=[serialize_market_price(row) for row in rows],
            message="Market prices retrieved successfully",
        )
    except Exception:
        current_app.logger.exception("Market price lookup failed")
        return error_response("Unable to retrieve market prices", 500)
    finally:
        if connection is not None:
            connection.close()


@market_bp.route("/compare", methods=["GET"])
def compare_market_prices():
    crop_name, error = _clean_query(request.args.get("crop_name"), "crop_name")
    if error or not crop_name:
        return error_response(error or "crop_name is required", 400)
    state, error = _clean_query(request.args.get("state"), "state")
    if error or not state:
        return error_response(error or "state is required", 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            rows = fetch_market_prices(
                cursor, crop_name=crop_name, state=state, limit=MAX_LIMIT
            )
        latest = latest_price_per_market(rows)
        latest.sort(
            key=lambda row: (
                row["modal_price"] is not None,
                Decimal(str(row["modal_price"] or 0)),
            ),
            reverse=True,
        )
        return success_response(
            data=[serialize_market_price(row) for row in latest],
            message="Market prices compared successfully",
        )
    except Exception:
        current_app.logger.exception("Market comparison failed")
        return error_response("Unable to compare market prices", 500)
    finally:
        if connection is not None:
            connection.close()


@market_bp.route("/trends", methods=["GET"])
def market_trends():
    crop_name, error = _clean_query(request.args.get("crop_name"), "crop_name")
    if error or not crop_name:
        return error_response(error or "crop_name is required", 400)
    market_name, error = _clean_query(request.args.get("market_name"), "market_name", 150)
    if error or not market_name:
        return error_response(error or "market_name is required", 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            rows = fetch_market_prices(
                cursor,
                crop_name=crop_name,
                market_name=market_name,
                limit=MAX_LIMIT,
                ascending=True,
            )
        history = [serialize_market_price(row) for row in rows]
        trend = estimate_linear_trend(rows)
        return success_response(
            data={
                "crop_name": crop_name,
                "market_name": market_name,
                "prices": history,
                "trend": trend,
                "disclaimer": "Trend estimates use recorded data and are not guaranteed prices.",
            },
            message="Market trends retrieved successfully",
        )
    except Exception:
        current_app.logger.exception("Market trend lookup failed")
        return error_response("Unable to retrieve market trends", 500)
    finally:
        if connection is not None:
            connection.close()


@market_bp.route("/recommendations", methods=["POST"])
@login_required
def market_recommendations():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 400)

    crop_name, error = _clean_query(payload.get("crop_name"), "crop_name")
    if error or not crop_name:
        return error_response(error or "crop_name is required", 400)

    quantity = _valid_quantity(payload.get("quantity"))
    if quantity is None:
        return error_response("quantity must be a positive number", 400)

    district, error = _clean_query(payload.get("district"), "district")
    if error:
        return error_response(error, 400)

    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            if district is None:
                cursor.execute(
                    "SELECT district FROM users WHERE user_id = %s",
                    (session["user_id"],),
                )
                profile = cursor.fetchone()
                district = profile["district"] if profile else None

            rows = fetch_market_prices(
                cursor,
                crop_name=crop_name,
                district=district,
                limit=MAX_LIMIT,
            )
        latest = [
            row for row in latest_price_per_market(rows)
            if row["modal_price"] is not None
        ]
        latest.sort(key=lambda row: Decimal(str(row["modal_price"])), reverse=True)
        recommendations = [serialize_market_price(row) for row in latest[:3]]
        return success_response(
            data={
                "crop_name": crop_name,
                "quantity": str(quantity),
                "recommendations": recommendations,
                "method": "Highest latest recorded modal price among matching markets",
                "disclaimer": "Recommendations use recorded data and are not guaranteed prices.",
            },
            message="Market recommendations retrieved successfully",
        )
    except Exception:
        current_app.logger.exception("Market recommendations failed")
        return error_response("Unable to generate market recommendations", 500)
    finally:
        if connection is not None:
            connection.close()
