from database import get_db_connection
from flask import Flask
from routes.bidding import bidding_bp

conn = get_db_connection()

try:
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO products
            (farmer_id, crop_name, quantity, unit,
             expected_price, minimum_price, status)
            VALUES (1, 'Demo Rice', 100, 'kg', 45, 30, 'open')"""
        )
        product_id = cur.lastrowid
    conn.commit()
finally:
    conn.close()

app = Flask(__name__)
app.secret_key = "test-secret"
app.register_blueprint(bidding_bp)
client = app.test_client()

with client.session_transaction() as session:
    session["user_id"] = 2
    session["role"] = "buyer"

print("1. PLACE BID")
r = client.post("/api/bids", json={
    "product_id": product_id,
    "bid_amount": 35,
    "quantity": 20
})
print(r.status_code, r.get_json())

bid_id = r.get_json()["data"]["bid_id"]

print("\n2. WITHDRAW BID")
r = client.patch(f"/api/bids/{bid_id}/withdraw")
print(r.status_code, r.get_json())
