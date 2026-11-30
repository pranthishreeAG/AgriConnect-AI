from services.market_service import (
    fetch_market_prices,
    latest_price_per_market,
    serialize_market_price,
)


def answer_question(connection, message, language="English"):
    normalized = message.casefold()
    is_kannada = language == "Kannada"

    with connection.cursor() as cursor:
        cursor.execute("SELECT DISTINCT crop_name FROM market_prices")
        crops = [row["crop_name"] for row in cursor.fetchall()]

        matched_crop = next(
            (crop for crop in sorted(crops, key=len, reverse=True)
             if crop.casefold() in normalized),
            None,
        )

        market_intent = any(
            word in normalized
            for word in (
                "price", "market", "mandi", "rate", "sell", "ಬೆಲೆ", "ಮಾರುಕಟ್ಟೆ"
            )
        )
        if matched_crop and market_intent:
            rows = fetch_market_prices(
                cursor, crop_name=matched_crop, limit=100
            )
            latest = latest_price_per_market(rows)
            latest = [row for row in latest if row["modal_price"] is not None]
            latest.sort(key=lambda row: row["recorded_date"], reverse=True)
            prices = latest[:3]
            if not prices:
                return (
                    f"{matched_crop}ಗೆ ಬೆಲೆ ದಾಖಲೆಗಳು ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ."
                    if is_kannada
                    else f"I couldn't find saved price records for {matched_crop}."
                )
            first = serialize_market_price(prices[0])
            source_note = (
                " (ಮಾದರಿ ಡೇಟಾ; ನೇರ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಅಲ್ಲ)"
                if is_kannada and "demo sample" in (first["source"] or "").casefold()
                else " (demo sample data, not a live market quote)"
                if "demo sample" in (first["source"] or "").casefold()
                else ""
            )
            if is_kannada:
                return (
                    f"{first['market_name']} ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ {matched_crop}ಗೆ "
                    f"ಕೊನೆಯ ದಾಖಲೆ ಬೆಲೆ {first['modal_price']} ರೂಪಾಯಿ / "
                    f"{first['price_unit']} ({first['recorded_date']}). "
                    f"ಮೂಲ: {first['source'] or 'ತಿಳಿದಿಲ್ಲ'}.{source_note}"
                )
            return (
                f"Latest saved record for {matched_crop}: ₹{first['modal_price']} "
                f"per {first['price_unit']} at {first['market_name']} "
                f"({first['recorded_date']}). Source: "
                f"{first['source'] or 'not specified'}.{source_note}"
            )

    if any(word in normalized for word in ("bid", "bidding", "ಬಿಡ್")):
        return (
            "ರೈತರು ಉತ್ಪನ್ನವನ್ನು ಪಟ್ಟಿ ಮಾಡುತ್ತಾರೆ; ಖರೀದಿದಾರರು ಬಿಡ್ ಮಾಡುತ್ತಾರೆ. "
            "ರೈತರು ತಮ್ಮ ಪಟ್ಟಿಗೆ ಬಂದ ಬಿಡ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಒಪ್ಪಿಕೊಳ್ಳಬಹುದು."
            if is_kannada
            else "Farmers list produce, buyers place bids, and the listing farmer can review and accept an offer."
        )
    if any(word in normalized for word in ("wallet", "deposit", "ಪಾವತಿ", "ವಾಲೆಟ್")):
        return (
            "ವಾಲೆಟ್ ಠೇವಣಿ ಈ ಪ್ರೋಟೋಟೈಪ್‌ನಲ್ಲಿ ಡೆಮೊ ಹಣ ಮಾತ್ರ; ಇದು ನಿಜವಾದ ಹಣ ವರ್ಗಾವಣೆ ಅಲ್ಲ."
            if is_kannada
            else "Wallet deposits in this prototype are demo funds only; no real money is transferred."
        )
    if any(word in normalized for word in ("reward", "points", "ಬಹುಮಾನ", "ಪಾಯಿಂಟ್")):
        return (
            "ನಿಮ್ಮ ಬಹುಮಾನ ಪಾಯಿಂಟ್‌ಗಳನ್ನು ನೋಡಲು ಖಾತೆಗೆ ಲಾಗಿನ್ ಮಾಡಿ. ಉಪಕರಣಗಳ ಪುಟದಲ್ಲಿ ಪಾಯಿಂಟ್ ವೆಚ್ಚವನ್ನು ಪರಿಶೀಲಿಸಿ."
            if is_kannada
            else "Log in to view your reward balance. Check the equipment page for each item's points cost."
        )
    if any(word in normalized for word in ("equipment", "tool", "ಉಪಕರಣ")):
        return (
            "ಉಪಕರಣ ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಲಭ್ಯವಿರುವ ವಸ್ತುಗಳು, ರಿಯಾಯಿತಿಗಳು ಮತ್ತು ಪಾಯಿಂಟ್ ವೆಚ್ಚಗಳನ್ನು ನೋಡಿ."
            if is_kannada
            else "Visit the equipment marketplace to see available items, listed discounts, and points costs."
        )
    if any(word in normalized for word in ("register", "account", "profile", "ನೋಂದಣಿ")):
        return (
            "ರೈತರು ಮತ್ತು ಖರೀದಿದಾರರು ಉಚಿತವಾಗಿ ಖಾತೆ ರಚಿಸಬಹುದು."
            if is_kannada
            else "Farmers and buyers can create an account for free."
        )

    if is_kannada:
        return (
            "ನಾನು ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ದಾಖಲೆಗಳು ಮತ್ತು AgriConnect ಬಳಸುವ ವಿಧಾನದಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಹುದು. "
            "ಒಂದು ಬೆಳೆ ಹೆಸರಿನೊಂದಿಗೆ ಬೆಲೆ ಅಥವಾ ಬಿಡ್ಡಿಂಗ್ ಬಗ್ಗೆ ಕೇಳಿ."
        )
    return (
        "I can help with AgriConnect features and saved market-price records. "
        "Ask about a crop's market price, bidding, wallet demo funds, rewards, or equipment."
    )
