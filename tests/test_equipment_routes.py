import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

from app import create_app


class EquipmentRouteTests(unittest.TestCase):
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

    def test_equipment_list_is_public_and_serializes_decimals(self):
        connection, cursor = self._connection()
        cursor.fetchall.return_value = [{
            "equipment_id": 3,
            "name": "Seed drill",
            "description": None,
            "category": "Planting",
            "price": Decimal("100.00"),
            "stock_quantity": 4,
            "image_path": None,
            "sponsor_name": None,
            "discount_percent": Decimal("5.00"),
            "points_required": 50,
            "status": "available",
            "created_at": datetime(2026, 11, 30, 12, 0),
        }]

        with patch("routes.equipment.get_db_connection", return_value=connection):
            response = self.client.get("/api/equipment")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"][0]["price"], "100.00")
        self.assertEqual(response.json["data"][0]["equipment_id"], 3)

    def test_equipment_detail_returns_not_found_for_missing_item(self):
        connection, cursor = self._connection()
        cursor.fetchone.return_value = None
        with patch("routes.equipment.get_db_connection", return_value=connection):
            response = self.client.get("/api/equipment/999")
        self.assertEqual(response.status_code, 404)

    def test_order_history_is_limited_to_logged_in_user(self):
        self._login(user_id=19)
        connection, cursor = self._connection()
        cursor.fetchall.return_value = []
        with patch("routes.equipment.get_db_connection", return_value=connection):
            response = self.client.get("/api/equipment/orders")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["orders"], [])
        self.assertEqual(cursor.execute.call_args.args[1], (19,))

    def test_order_requires_login(self):
        response = self.client.post(
            "/api/equipment/orders",
            json={"equipment_id": 3, "quantity": 1},
        )
        self.assertEqual(response.status_code, 401)

    def test_invalid_quantity_is_rejected_before_database_access(self):
        self._login()
        with patch("routes.equipment.get_db_connection") as get_connection:
            response = self.client.post(
                "/api/equipment/orders",
                json={"equipment_id": 3, "quantity": 0},
            )
        self.assertEqual(response.status_code, 400)
        get_connection.assert_not_called()

    def test_order_uses_database_price_and_updates_stock_atomically(self):
        self._login(user_id=12)
        connection, cursor = self._connection()
        cursor.fetchone.return_value = {
            "equipment_id": 3,
            "price": Decimal("100.00"),
            "stock_quantity": 4,
            "discount_percent": Decimal("10.00"),
            "status": "available",
        }
        cursor.lastrowid = 29

        with patch("routes.equipment.get_db_connection", return_value=connection):
            response = self.client.post(
                "/api/equipment/orders",
                json={"equipment_id": 3, "quantity": 2, "total_amount": 0},
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["data"]["total_amount"], "180.00")
        self.assertEqual(response.json["data"]["discount_amount"], "20.00")
        self.assertEqual(cursor.execute.call_count, 3)
        self.assertEqual(cursor.execute.call_args_list[1].args[1],
                         (12, 3, 2, Decimal("100.00"), Decimal("20.00"), Decimal("180.00")))
        self.assertEqual(cursor.execute.call_args_list[2].args[1], (2, "available", 3))
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()

    def test_order_cannot_exceed_stock(self):
        self._login()
        connection, cursor = self._connection()
        cursor.fetchone.return_value = {
            "equipment_id": 3,
            "price": Decimal("100.00"),
            "stock_quantity": 1,
            "discount_percent": Decimal("0.00"),
            "status": "available",
        }
        with patch("routes.equipment.get_db_connection", return_value=connection):
            response = self.client.post(
                "/api/equipment/orders",
                json={"equipment_id": 3, "quantity": 2},
            )
        self.assertEqual(response.status_code, 409)
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()

    def test_equipment_creation_is_admin_only(self):
        self._login(role="farmer")
        response = self.client.post(
            "/api/equipment",
            json={"name": "Seed drill", "price": 100, "stock_quantity": 3},
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
