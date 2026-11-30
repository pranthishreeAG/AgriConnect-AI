import unittest

from api_responses import success_response
from app import create_app
from routes.decorators import role_required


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


if __name__ == "__main__":
    unittest.main()