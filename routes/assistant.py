
from flask import Blueprint, request, jsonify

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")


def get_farming_response(message):
    message = message.lower().strip()

    if any(word in message for word in ["hello", "hi", "hey"]):
        return "Hello! Welcome to AgriConnect AI. How can I help you with farming today?"

    if any(word in message for word in ["rice", "paddy"]):
        return (
            "Rice cultivation generally requires suitable soil, adequate water "
            "and proper nutrient management. Choose a variety suitable for your "
            "region and season. Are you looking for guidance on planting, irrigation "
            "or pest management?"
        )

    if any(word in message for word in ["wheat"]):
        return (
            "Wheat grows best in well-drained soil and suitable cool-season "
            "conditions. Proper sowing time, irrigation and nutrient management "
            "are important for healthy growth."
        )

    if any(word in message for word in ["irrigation", "water"]):
        return (
            "Irrigation requirements depend on crop type, soil and weather. "
            "Check soil moisture regularly and avoid unnecessary watering. "
            "Drip irrigation can help reduce water wastage."
        )

    if any(word in message for word in ["fertilizer", "fertiliser", "manure"]):
        return (
            "Fertilizer requirements depend on the crop and soil nutrient levels. "
            "A soil test is the best starting point before selecting fertilizers. "
            "Avoid applying more than the recommended amount."
        )

    if any(word in message for word in ["pest", "insect", "bug"]):
        return (
            "For pest management, first identify the pest and check how much "
            "of the crop is affected. Regular field monitoring and integrated "
            "pest management can help. Ask a local agricultural expert before "
            "using any pesticide."
        )

    if any(word in message for word in ["disease", "yellow leaves", "spots"]):
        return (
            "Crop symptoms can have several causes, including disease, nutrient "
            "deficiency and water stress. Check the affected leaves and growing "
            "conditions. You can describe the symptoms or share a crop photo "
            "for further discussion."
        )

    if any(word in message for word in ["weather", "rain", "climate"]):
        return (
            "Weather affects sowing, irrigation and harvesting decisions. "
            "Check your local weather forecast before carrying out field activities."
        )

    if any(word in message for word in ["market price", "crop price", "price"]):
        return (
            "You can check the AgriConnect marketplace for crop listings. "
            "Compare local market prices before deciding your selling price."
        )

    if any(word in message for word in ["thank", "thanks"]):
        return "You're welcome! Feel free to ask another farming question."

    return (
        "I'm your AgriConnect farming assistant. I can help with general "
        "questions about crops, irrigation, fertilizers, pests and farming "
        "practices. Please provide a little more detail about your question."
    )


@assistant_bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    message = data.get("message", "")

    if not isinstance(message, str) or not message.strip():
        return jsonify({
            "success": False,
            "message": "Please enter a question.",
            "data": None
        }), 400

    if len(message) > 1000:
        return jsonify({
            "success": False,
            "message": "Your question must be under 1000 characters.",
            "data": None
        }), 400

    reply = get_farming_response(message)

    return jsonify({
        "success": True,
        "message": "Response generated successfully.",
        "data": {
            "reply": reply
        }
    }), 200
