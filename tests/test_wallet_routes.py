import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

from app import create_app


class WalletRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

    def _connection(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        return connection, cursor

    def _login(self, role="buyer", user_id=12):
        with self.client.session_transaction() as user_session:
            user_session["user_id"] = user_id
            user_session["role"] = role

    def test_wallet_balance_is_buyer_only_and_serialized(self):
        self._login()
        connection, cursor = self._connection()
        cursor.fetchone.return_value = {
            "wallet_id": 4,
            "balance": Decimal("125.50"),
        }
        with patch("routes.wallet.get_db_connection", return_value=connection):
            response = self.client.get("/api/wallet")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["balance"], "125.50")
        self.assertEqual(cursor.execute.call_args.args[1], (12,))

    def test_wallet_history_uses_logged_in_buyer(self):
        self._login(user_id=14)
        connection, cursor = self._connection()
        cursor.fetchall.return_value = [{
            "wallet_transaction_id": 9,
            "transaction_id": None,
            "amount": Decimal("25.00"),
            "transaction_type": "deposit",
            "status": "successful",
            "reference_number": "demo-ref",
            "description": "Demo funding",
            "created_at": datetime(2026, 11, 30, 12, 0),
        }]
        with patch("routes.wallet.get_db_connection", return_value=connection):
            response = self.client.get("/api/wallet/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["transactions"][0]["amount"], "25.00")
        self.assertEqual(cursor.execute.call_args.args[1], (14,))

    def test_demo_deposit_updates_wallet_and_writes_history_in_one_transaction(self):
        self._login()
        connection, cursor = self._connection()
        cursor.fetchone.side_effect = [
            {"user_id": 12, "role": "buyer"},
            {"wallet_id": 4, "balance": Decimal("25.00")},
        ]
        cursor.lastrowid = 81
        with patch("routes.wallet.get_db_connection", return_value=connection):
            response = self.client.post("/api/wallet/deposit", json={"amount": 10})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["data"]["is_demo"])
        self.assertEqual(response.json["data"]["balance"], "35.00")
        self.assertEqual(cursor.execute.call_count, 4)
        self.assertEqual(cursor.execute.call_args_list[2].args[1], (Decimal("35.00"), 4))
        history_values = cursor.execute.call_args_list[3].args[1]
        self.assertEqual(history_values[0:2], (4, Decimal("10")))
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()

    def test_payment_debits_balance_and_marks_sale_paid_atomically(self):
        self._login()
        connection, cursor = self._connection()
        cursor.fetchone.side_effect = [
            {"transaction_id": 6, "buyer_id": 12, "farmer_id": 22,
             "total_amount": Decimal("30.00"), "payment_status": "pending"},
            {"wallet_id": 4, "balance": Decimal("100.00")},
        ]
        with patch("routes.wallet.get_db_connection", return_value=connection), \
             patch("routes.wallet.award_points") as award:
            response = self.client.post(
                "/api/wallet/pay", json={"transaction_id": 6, "amount": 1}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["balance"], "70.00")
        self.assertEqual(response.json["data"]["payment_status"], "paid")
        self.assertEqual(cursor.execute.call_args_list[2].args[1], (Decimal("70.00"), 4))
        self.assertEqual(cursor.execute.call_args_list[4].args[1], (6,))
        self.assertEqual(award.call_count, 2)
        connection.commit.assert_called_once()

    def test_duplicate_payment_is_rejected(self):
        self._login()
        connection, cursor = self._connection()
        cursor.fetchone.return_value = {
            "transaction_id": 6, "buyer_id": 12,
            "total_amount": Decimal("30.00"), "payment_status": "paid",
        }
        with patch("routes.wallet.get_db_connection", return_value=connection):
            response = self.client.post("/api/wallet/pay", json={"transaction_id": 6})
        self.assertEqual(response.status_code, 409)
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()

    def test_refund_restores_balance_and_marks_sale_refunded_atomically(self):
        self._login(role="admin")
        connection, cursor = self._connection()
        cursor.fetchone.side_effect = [
            {"transaction_id": 6, "buyer_id": 12, "payment_status": "paid"},
            {"wallet_transaction_id": 44, "wallet_id": 4,
             "amount": Decimal("30.00")},
            {"wallet_id": 4, "balance": Decimal("70.00")},
        ]
        with patch("routes.wallet.get_db_connection", return_value=connection):
            response = self.client.post("/api/wallet/refund", json={"transaction_id": 6})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["balance"], "100.00")
        self.assertEqual(response.json["data"]["payment_status"], "refunded")
        self.assertEqual(cursor.execute.call_args_list[3].args[1], (Decimal("100.00"), 4))
        self.assertEqual(cursor.execute.call_args_list[5].args[1], (6,))
        connection.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
