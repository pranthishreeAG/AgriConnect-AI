import unittest
from unittest.mock import MagicMock, patch

from app import create_app


class AssistantAndPageTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

    def test_market_insights_page_loads(self):
        response = self.client.get("/market-insights")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"sample data", response.data)

    def test_assistant_rejects_unsupported_language(self):
        response = self.client.post(
            "/api/assistant/chat",
            json={"message": "help", "language": "Hindi"},
        )
        self.assertEqual(response.status_code, 400)

    def test_assistant_answers_and_closes_connection(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = []
        with patch("routes.assistant.get_db_connection", return_value=connection):
            response = self.client.post(
                "/api/assistant/chat",
                json={"message": "How do bids work?", "language": "English"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertIn("buyers place bids", response.json["data"]["reply"])
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
