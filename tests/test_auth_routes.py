import unittest
from unittest.mock import MagicMock, patch

from api_responses import success_response
from app import create_app
from routes.decorators import role_required
from werkzeug.security import check_password_hash, generate_password_hash


class AuthRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

        @role_required("buyer")
        def buyer_only():
            return success_response(data={"allowed": True})

        self.app.add_url_rule(
            "/test/buyer-only",
            view_func=buyer_only,
        )

    def test_current_user_requires_login(self):
        response = self.client.get("/api/auth/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json["success"], False)
        self.assertIsNone(response.json["data"])

    def test_current_user_uses_session(self):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 7
            user_session["full_name"] = "Ravi Kumar"
            user_session["email"] = "ravi@example.com"
            user_session["role"] = "farmer"
            user_session["password_hash"] = "must-not-be-returned"

        response = self.client.get("/api/auth/me")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["user_id"], 7)
        self.assertEqual(response.json["data"]["role"], "farmer")
        self.assertNotIn("password_hash", response.json["data"])

    def test_logout_requires_login(self):
        response = self.client.post("/api/auth/logout")

        self.assertEqual(response.status_code, 401)

    def test_logout_clears_session(self):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 7
            user_session["role"] = "farmer"

        logout_response = self.client.post("/api/auth/logout")
        me_response = self.client.get("/api/auth/me")

        self.assertEqual(logout_response.status_code, 200)
        self.assertEqual(me_response.status_code, 401)

    def test_buyer_route_requires_login(self):
        response = self.client.get("/test/buyer-only")

        self.assertEqual(response.status_code, 401)

    def test_farmer_cannot_access_buyer_route(self):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 7
            user_session["role"] = "farmer"

        response = self.client.get("/test/buyer-only")

        self.assertEqual(response.status_code, 403)

    def test_buyer_can_access_buyer_route(self):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = 8
            user_session["role"] = "buyer"

        response = self.client.get("/test/buyer-only")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["success"])

    def test_registration_saves_password_hash_and_returns_public_fields(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.lastrowid = 21

        with patch("routes.auth.get_db_connection", return_value=connection):
            response = self.client.post(
                "/api/auth/register",
                json={
                    "full_name": "Ravi Kumar",
                    "email": "RAVI@example.com",
                    "password": "demo-password",
                    "role": "farmer",
                },
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["data"]["user_id"], 21)
        self.assertNotIn("password", response.json["data"])
        self.assertNotIn("password_hash", response.json["data"])
        user_insert = next(
            call for call in cursor.execute.call_args_list
            if "INSERT INTO users" in call.args[0]
        )
        stored_hash = user_insert.args[1][3]
        self.assertNotEqual(stored_hash, "demo-password")
        self.assertTrue(check_password_hash(stored_hash, "demo-password"))
        connection.commit.assert_called_once()

    def test_login_verifies_hash_and_starts_public_session(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = {
            "user_id": 31,
            "full_name": "Ravi Kumar",
            "email": "ravi@example.com",
            "password_hash": generate_password_hash("demo-password"),
            "role": "buyer",
        }

        with patch("routes.auth.get_db_connection", return_value=connection):
            response = self.client.post(
                "/api/auth/login",
                json={"email": "RAVI@example.com", "password": "demo-password"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["role"], "buyer")
        self.assertNotIn("password_hash", response.json["data"])
        with self.client.session_transaction() as user_session:
            self.assertEqual(user_session["user_id"], 31)
            self.assertEqual(user_session["role"], "buyer")
            self.assertNotIn("password_hash", user_session)

    def test_bad_login_is_rejected_without_opening_database(self):
        with patch("routes.auth.get_db_connection") as get_connection:
            response = self.client.post(
                "/api/auth/login",
                json={"email": "not-an-email", "password": "demo-password"},
            )
        self.assertEqual(response.status_code, 400)
        get_connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
