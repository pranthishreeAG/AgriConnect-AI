from flask import Flask
from routes.transactions import transactions_bp

app = Flask(__name__)
app.secret_key = "test-secret"
app.register_blueprint(transactions_bp)

client = app.test_client()

print("TEST 1: Unauthenticated request")
r = client.get("/api/transactions")
print(r.status_code, r.json)

print("\nTEST 2: Buyer transaction list")
ctx = client.session_transaction()
s = ctx.__enter__()
s["user_id"] = 2
s["role"] = "buyer"
ctx.__exit__(None, None, None)

r = client.get("/api/transactions")
print(r.status_code, r.json)

print("\nTEST 3: Transaction details")
r = client.get("/api/transactions/1")
print(r.status_code, r.json)
