from flask import Flask
from werkzeug.exceptions import HTTPException

from api_responses import error_response
from config import Config
from routes.auth import auth_bp
from routes.rewards import rewards_bp
from routes.wallet import wallet_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.register_blueprint(auth_bp)
    app.register_blueprint(wallet_bp)
    app.register_blueprint(rewards_bp)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        status_code = error.code or 500
        messages = {
            404: "Endpoint not found",
            405: "Method not allowed",
        }
        message = messages.get(status_code, "Request could not be completed")

        return error_response(
            message=message,
            status_code=status_code,
        )

    @app.errorhandler(500)
    def internal_server_error(_error):
        return error_response(
            message="An internal server error occurred",
            status_code=500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)