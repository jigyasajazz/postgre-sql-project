import unittest
from decimal import Decimal

from app import app, money


class AppTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, SECRET_KEY="test-only-secret")
        self.client = app.test_client()

    def test_money_validation(self):
        self.assertEqual(money("12.30"), Decimal("12.30"))
        for invalid in ("0", "-1", "1.001", "NaN", "Infinity", "10000000000", "abc", None):
            with self.subTest(invalid=invalid):
                self.assertIsNone(money(invalid))

    def test_private_page_redirects_to_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_forms_require_csrf_token(self):
        self.assertEqual(self.client.post("/register", data={}).status_code, 400)

    def test_registration_validates_before_database_access(self):
        self.client.get("/register")
        with self.client.session_transaction() as session:
            token = session["csrf_token"]
        response = self.client.post("/register", data={
            "csrf_token": token, "name": "A", "email": "invalid",
            "phone": "12", "account_type": "savings", "password": "short",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"valid email", response.data)


if __name__ == "__main__":
    unittest.main()
