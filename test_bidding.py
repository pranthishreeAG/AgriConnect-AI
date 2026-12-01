from flask import Flask
from routes.bidding import bidding_bp

app = Flask(__name__)
app.secret_key = "test-secret"
app.register_blueprint(bidding_bp)

client = app.test_client()

with client.session_transaction() as session:
    session["user_id"] = 2
    session["role"] = "buyer"

print("\n1. PLACE BID")
r = client.post("/api/bids", json={
    "product_id": 1,
    "bid_amount": 35,
    "quantity": 50
})
print(r.status_code, r.get_json())

print("\n2. UPDATE BID")
r = client.put("/api/bids/1", json={
    "bid_amount": 36,
    "quantity": 60
})
print(r.status_code, r.get_json())

print("\n3. VIEW MY BIDS")
r = client.get("/api/bids/my")
print(r.status_code, r.get_json())

with client.session_transaction() as session:
    session["user_id"] = 1
    session["role"] = "farmer"

print("\n4. VIEW PRODUCT BIDS")
r = client.get("/api/products/1/bids")
print(r.status_code, r.get_json())

print("\n5. ACCEPT BID")
r = client.post("/api/bids/1/accept", json={})
print(r.status_code, r.get_json())
