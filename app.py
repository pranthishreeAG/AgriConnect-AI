
from flask import Flask, render_template
from werkzeug.exceptions import HTTPException

from api_responses import error_response
from config import Config

from routes.auth import auth_bp
from routes.rewards import rewards_bp
from routes.wallet import wallet_bp
from routes.products import products_bp
from routes.bidding import bidding_bp
from routes.transactions import transactions_bp
from routes.equipment import equipment_bp
from routes.decorators import page_role_required
from routes.assistant import assistant_bp
from routes.market_prices import market_prices_bp
from routes.notifications import notifications_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # --------------------------------------------------
    # FRONTEND PAGES
    # --------------------------------------------------

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/login")
    def login_page():
        return render_template("login.html")

    @app.route("/register")
    def register_page():
        return render_template("register.html")

    @app.route("/market")
    def market_page():
        return render_template("market.html")

    # --------------------------------------------------
    # ROLE-PROTECTED DASHBOARDS
    # --------------------------------------------------

    @app.route("/farmer-dashboard")
    @page_role_required("farmer")
    def farmer_dashboard():
        return render_template("farmer_dashboard.html")

    @app.route("/buyer-dashboard")
    @page_role_required("buyer")
    def buyer_dashboard():
        return render_template("buyer_dashboard.html")

    @app.route("/admin-dashboard")
    @page_role_required("admin")
    def admin_dashboard():
        return render_template("admin_dashboard.html")

    @app.route("/admin/equipment-orders")
    @page_role_required("admin")
    def admin_equipment_orders_page():
        return render_template("admin_equipment_orders.html")

    @app.route("/admin/market-prices")
    @page_role_required("admin")
    def admin_market_prices_page():
        return render_template("admin_market_prices.html")

    # --------------------------------------------------
    # OTHER FRONTEND PAGES
    # --------------------------------------------------

    @app.route("/transactions")
    def transactions_page():
        return render_template("transactions.html")

    @app.route("/product/<int:product_id>")
    def product_details(product_id):
        return render_template(
            "product_details.html",
            product_id=product_id
        )

    @app.route("/wallet")
    def wallet_page():
        return render_template("wallet.html")

    @app.route("/assistant")
    def assistant_page():
        return render_template("assistant.html")

    @app.route("/market-analysis")
    def market_analysis_page():
        return render_template("market_analysis.html")

    @app.route("/equipment")
    def equipment_page():
        return render_template("equipment.html")

    # --------------------------------------------------
    # FARMER NOTIFICATIONS PAGE
    # --------------------------------------------------

    @app.route("/notifications")
    @page_role_required("farmer")
    def notifications_page():
        return render_template("notifications.html")

    # --------------------------------------------------
    # BACKEND API BLUEPRINTS
    # --------------------------------------------------

    app.register_blueprint(auth_bp)
    app.register_blueprint(rewards_bp)
    app.register_blueprint(wallet_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(bidding_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(equipment_bp)
    app.register_blueprint(assistant_bp)
    app.register_blueprint(market_prices_bp)
    app.register_blueprint(notifications_bp)

    # --------------------------------------------------
    # HTTP ERROR HANDLER
    # --------------------------------------------------

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        status_code = error.code or 500

        messages = {
            404: "Endpoint not found",
            405: "Method not allowed",
        }

        message = messages.get(
            status_code,
            "Request could not be completed"
        )

        return error_response(
            message=message,
            status_code=status_code
        )

    # --------------------------------------------------
    # INTERNAL SERVER ERROR HANDLER
    # --------------------------------------------------

    @app.errorhandler(500)
    def internal_server_error(_error):
        return error_response(
            message="An internal server error occurred",
            status_code=500
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
