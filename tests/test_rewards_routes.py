import unittest
from unittest.mock import MagicMock, patch

from app import create_app


class RewardsRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

    def _login(self, user_id=17, role="farmer"):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = user_id
            user_session["role"] = role

    def test_balance_requires_login(self):
        response = self.client.get("/api/rewards")
        self.assertEqual(response.status_code, 401)

    def test_balance_is_scoped_to_session_user(self):
        self._login(user_id=17)
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = {"earned_points": 95, "redeemed_points": 20}

        with patch("routes.rewards.get_db_connection", return_value=connection):
            response = self.client.get("/api/rewards")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"], {
            "earned_points": 95,
            "redeemed_points": 20,
            "available_points": 75,
        })
        self.assertEqual(cursor.execute.call_args.args[1], (17,))

    def test_history_is_scoped_to_session_user(self):
        self._login(user_id=23)
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = []

        with patch("routes.rewards.get_db_connection", return_value=connection):
            response = self.client.get("/api/rewards/history")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["history"], [])
        self.assertEqual(cursor.execute.call_args.args[1], (23,))

    def test_redemption_requires_buyer_role(self):
        self._login(user_id=23, role="farmer")
        with patch("routes.rewards.get_db_connection") as get_connection:
            response = self.client.post(
                "/api/rewards/redeem",
                json={"equipment_id": 1, "points": 5},
            )
        self.assertEqual(response.status_code, 403)
        get_connection.assert_not_called()

    def test_invalid_redemption_is_rejected_before_database_access(self):
        self._login(user_id=23, role="buyer")
        with patch("routes.rewards.get_db_connection") as get_connection:
            response = self.client.post(
                "/api/rewards/redeem",
                json={"equipment_id": 1, "points": -5},
            )
        self.assertEqual(response.status_code, 400)
        get_connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
