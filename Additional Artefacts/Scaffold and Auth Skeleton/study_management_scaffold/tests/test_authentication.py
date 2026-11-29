"""Authentication tests. Each test runs against a fresh temporary database."""
import re
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from werkzeug.security import check_password_hash

from Data_Access import database
from app import create_app

PASSWORD = "correct-horse-battery"


class AuthTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._original_path = database.DATABASE_PATH
        database.DATABASE_PATH = Path(self._tmp.name) / "test.db"
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
        self.client = self.app.test_client()

    def tearDown(self):
        database.DATABASE_PATH = self._original_path
        self._tmp.cleanup()

    # --- helpers -----------------------------------------------------------
    def token(self, client, path):
        html = client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def post_form(self, client, path, form_page=None, **fields):
        fields["csrf_token"] = self.token(client, form_page or path)
        return client.post(path, data=fields)

    def register(self, email="a@example.com", password=PASSWORD, client=None, **extra):
        return self.post_form(client or self.client, "/register",
                              email=email, password=password, **extra)

    def login(self, email="a@example.com", password=PASSWORD, client=None):
        return self.post_form(client or self.client, "/login",
                              email=email, password=password)

    def logout(self, client=None):
        client = client or self.client
        return self.post_form(client, "/logout", form_page="/dashboard")

    def user_rows(self):
        with closing(database.get_connection()) as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM users")]

    def new_client(self):
        return self.app.test_client()


class RequiredTests(AuthTestCase):
    def test_1_valid_login(self):
        self.register()
        self.logout()
        response = self.login()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/dashboard"))
        dashboard = self.client.get("/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("a@example.com", dashboard.get_data(as_text=True))

    def test_2_wrong_password_and_unknown_email_get_same_generic_error(self):
        self.register()
        self.logout()
        wrong = self.login(password="not-the-password")
        unknown = self.login(email="nobody@example.com")
        for response in (wrong, unknown):
            self.assertEqual(response.status_code, 401)
            self.assertIn("Invalid email or password.", response.get_data(as_text=True))
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_3_empty_fields_rejected_on_login_and_register(self):
        for email, password in [("", ""), ("a@example.com", ""), ("", PASSWORD)]:
            login = self.login(email=email, password=password)
            self.assertEqual(login.status_code, 400)
            self.assertIn("required", login.get_data(as_text=True))
            register = self.register(email=email, password=password)
            self.assertEqual(register.status_code, 400)
            self.assertIn("required", register.get_data(as_text=True))
        self.assertEqual(self.user_rows(), [])
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_4_dashboard_without_login_redirects_to_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))
        self.assertNotIn("Dashboard", response.get_data(as_text=True))

    def test_5_duplicate_email_rejected_even_with_different_case(self):
        self.assertEqual(self.register().status_code, 302)
        other = self.new_client()
        for email in ("a@example.com", "  A@Example.COM "):
            response = self.register(email=email, client=other)
            self.assertEqual(response.status_code, 409)
            self.assertIn("already exists", response.get_data(as_text=True))
        self.assertEqual(len(self.user_rows()), 1)


class SecurityRuleTests(AuthTestCase):
    def test_6_role_assigned_automatically_and_client_value_ignored(self):
        response = self.register(role="Administrator")
        self.assertEqual(response.status_code, 302)
        rows = self.user_rows()
        self.assertEqual(rows[0]["role"], "Registered User")
        self.assertIn("Registered User", self.client.get("/dashboard").get_data(as_text=True))

    def test_7_password_stored_hashed_not_plain(self):
        self.register()
        stored = self.user_rows()[0]["password_hash"]
        self.assertNotEqual(stored, PASSWORD)
        self.assertTrue(check_password_hash(stored, PASSWORD))
        self.assertNotIn(PASSWORD.encode(), database.DATABASE_PATH.read_bytes())

    def test_8_logout_ends_session(self):
        self.register()
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertEqual(self.logout().status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_9_logout_needs_post_and_csrf_token(self):
        self.register()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)  # still logged in
        anonymous = self.new_client()
        self.assertEqual(anonymous.post("/login", data={"email": "a@example.com",
                                                        "password": PASSWORD}).status_code, 400)

    def test_10_each_user_sees_only_their_own_data(self):
        client_a, client_b = self.new_client(), self.new_client()
        self.register("a@example.com", client=client_a)
        self.register("b@example.com", client=client_b)
        page_a = client_a.get("/dashboard").get_data(as_text=True)
        page_b = client_b.get("/dashboard").get_data(as_text=True)
        self.assertIn("a@example.com", page_a)
        self.assertNotIn("b@example.com", page_a)
        self.assertIn("b@example.com", page_b)
        self.assertNotIn("a@example.com", page_b)

    def test_11_gate_rejects_forged_cookie_and_deleted_user(self):
        forged = self.new_client()
        forged.set_cookie("session", "forged-value")
        self.assertEqual(forged.get("/dashboard").status_code, 302)

        self.register()
        with closing(database.get_connection()) as conn, conn:
            conn.execute("DELETE FROM users")
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_12_short_password_rejected(self):
        response = self.register(password="short")
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 8", response.get_data(as_text=True))
        self.assertEqual(self.user_rows(), [])

    def test_dashboard_not_cached(self):
        self.register()
        self.assertEqual(self.client.get("/dashboard").headers["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
