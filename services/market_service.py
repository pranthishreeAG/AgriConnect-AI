from datetime import date
from decimal import Decimal


def fetch_market_prices(
    cursor,
    crop_name=None,
    district=None,
    state=None,
    recorded_date=None,
    market_name=None,
    limit=500,
    ascending=False,
):
    clauses = []
    values = []

    for column, value in (
        ("crop_name", crop_name),
        ("district", district),
        ("state", state),
        ("market_name", market_name),
    ):
        if value:
            clauses.append(f"LOWER({column}) = LOWER(%s)")
            values.append(value)

    if recorded_date:
        clauses.append("recorded_date = %s")
        values.append(recorded_date)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    ordering = "ASC" if ascending else "DESC"
    values.append(limit)

    cursor.execute(
        f"""SELECT market_price_id, crop_name, market_name, district, state,
                   min_price, max_price, modal_price, price_unit,
                   recorded_date, source
            FROM market_prices
            {where_sql}
            ORDER BY recorded_date {ordering}, market_price_id {ordering}
            LIMIT %s""",
        tuple(values),
    )
    return cursor.fetchall()


def serialize_market_price(row):
    result = dict(row)
    for field in ("min_price", "max_price", "modal_price"):
        if result[field] is not None:
            result[field] = str(result[field])
    if isinstance(result["recorded_date"], date):
        result["recorded_date"] = result["recorded_date"].isoformat()
    return result


def latest_price_per_market(rows):
    latest = {}
    for row in rows:
        market = row["market_name"]
        if market not in latest:
            latest[market] = row
    return list(latest.values())


def estimate_linear_trend(rows):
    points = [
        Decimal(str(row["modal_price"]))
        for row in rows
        if row.get("modal_price") is not None
    ]
    if len(points) < 2:
        return {
            "direction": "insufficient_data",
            "estimated_next_modal_price": None,
            "change_percent": None,
            "method": "linear trend across recorded modal prices",
        }

    points = points[-8:]
    count = len(points)
    x_mean = Decimal(count - 1) / Decimal(2)
    y_mean = sum(points) / Decimal(count)
    denominator = sum((Decimal(i) - x_mean) ** 2 for i in range(count))
    slope = sum(
        (Decimal(i) - x_mean) * (value - y_mean)
        for i, value in enumerate(points)
    ) / denominator
    predicted = max(Decimal("0"), points[-1] + slope)
    percent = (
        ((predicted - points[-1]) / points[-1]) * Decimal("100")
        if points[-1] > 0
        else Decimal("0")
    )

    if slope > Decimal("0.005"):
        direction = "up"
    elif slope < Decimal("-0.005"):
        direction = "down"
    else:
        direction = "stable"

    return {
        "direction": direction,
        "estimated_next_modal_price": str(predicted.quantize(Decimal("0.01"))),
        "change_percent": str(percent.quantize(Decimal("0.01"))),
        "method": "linear trend across recorded modal prices",
    }
