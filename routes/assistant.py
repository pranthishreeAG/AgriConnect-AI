from flask import Blueprint, current_app, request

from api_responses import error_response, success_response
from database import get_db_connection
from services.assistant_service import answer_question


assistant_bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")
SUPPORTED_LANGUAGES = {"English", "Kannada"}


@assistant_bp.route("/chat", methods=["POST"])
def chat():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object", 400)

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return error_response("message is required", 400)
    message = message.strip()
    if len(message) > 1000:
        return error_response("message must be 1000 characters or fewer", 400)

    language = payload.get("language", "English")
    if not isinstance(language, str) or language not in SUPPORTED_LANGUAGES:
        return error_response("language must be English or Kannada", 400)

    connection = None
    try:
        connection = get_db_connection()
        reply = answer_question(connection, message, language)
        return success_response(
            data={"reply": reply, "language": language},
            message="Assistant response generated successfully",
        )
    except Exception:
        current_app.logger.exception("Assistant request failed")
        return error_response("Unable to generate an assistant response", 500)
    finally:
        if connection is not None:
            connection.close()
