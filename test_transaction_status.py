from flask import Flask
from routes.transactions import transactions_bp

app = Flask(__name__)
app.secret_key = "test-secret"
app.register_blueprint(transactions_bp)
client = app.test_client()

with client.session_transaction() as s:
    s["user_id"] = 2
    s["role"] = "buyer"

r = client.patch(
    "/api/transactions/1/status",
    json={"status": "processing"}
)
print("UPDATE:", r.status_code, r.json)

r = client.get("/api/transactions/1")
print("VERIFY:", r.status_code, r.json["data"]["transaction"]["status"])
