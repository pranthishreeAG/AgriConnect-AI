from database import get_db_connection
from werkzeug.security import generate_password_hash

conn = get_db_connection()

try:
    with conn.cursor() as cur:
        accounts = [
            ("Demo Farmer", "demo.farmer@agriconnect.test", "farmer"),
            ("Demo Buyer", "demo.buyer@agriconnect.test", "buyer")
        ]

        ids = {}

        for name, email, role in accounts:
            cur.execute(
                "SELECT user_id FROM users WHERE email=%s", (email,)
            )
            row = cur.fetchone()

            if row:
                ids[role] = row["user_id"]
            else:
                cur.execute(
                    """INSERT INTO users
                    (full_name, email, password_hash, role)
                    VALUES (%s, %s, %s, %s)""",
                    (name, email, generate_password_hash("DemoOnly123!"), role)
                )
                ids[role] = cur.lastrowid

        cur.execute(
            """SELECT product_id FROM products
            WHERE farmer_id=%s AND crop_name=%s AND status='open'""",
            (ids["farmer"], "Demo Maize")
        )
        row = cur.fetchone()

        if row:
            product_id = row["product_id"]
        else:
            cur.execute(
                """INSERT INTO products
                (farmer_id, crop_name, quantity, unit,
                 expected_price, minimum_price, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'open')""",
                (ids["farmer"], "Demo Maize", 100, "kg", 40, 30)
            )
            product_id = cur.lastrowid

    conn.commit()
    print("Demo farmer ID:", ids["farmer"])
    print("Demo buyer ID:", ids["buyer"])
    print("Demo product ID:", product_id)
    print("Demo data created successfully.")

except Exception:
    conn.rollback()
    raise
finally:
    conn.close()
