import os
import subprocess
import sys
from dataclasses import replace
from unittest.mock import patch

from app import accounts, config, db

from .support import PASSWORD, ApiTestCase


class ErrorsTest(ApiTestCase):
    def test_unknown_address(self):
        self.assert_error(self.get("nothing-here"), 404, "http_error")

    def test_unexpected_error_hides_details_and_logs_no_personal_data(self):
        with (
            patch.object(accounts, "register", side_effect=ValueError("asha@example.com")),
            self.assertLogs("portal", "ERROR") as logs,
        ):
            answer = self.register("asha@example.com")
        self.assert_error(answer, 500, "server_error")
        self.assertNotIn("asha", answer.text)
        self.assertIn("ValueError", logs.output[0])
        self.assertNotIn("asha", logs.output[0])

    def test_failed_email_is_logged_without_the_address(self):
        with (
            patch("app.emails._write_outbox", side_effect=OSError("asha@example.com")),
            self.assertLogs("portal", "ERROR") as logs,
        ):
            self.assertEqual(self.register("asha@example.com").status_code, 202)
        self.assertNotIn("asha", logs.output[0])


class DatabaseTest(ApiTestCase):
    def test_migrations_run_once(self):
        conn = db.connect(self.settings)
        self.addCleanup(conn.close)
        self.assertEqual(db.migrate(conn), [])

    def test_failed_transaction_saves_nothing(self):
        conn = db.connect(self.settings)
        self.addCleanup(conn.close)
        with self.assertRaises(ZeroDivisionError), db.transaction(conn):
            conn.execute("INSERT INTO attempts VALUES ('x', 'x', 1)")
            _ = 1 / 0
        self.assertEqual(self.sql("SELECT * FROM attempts"), [])


class SettingsTest(ApiTestCase):
    def test_production_refuses_unsafe_settings(self):
        with self.assertRaises(RuntimeError) as caught:
            config.check(replace(self.settings, environment="production"))
        for name in ("TURSO_DATABASE_URL", "EMAIL_BACKEND", "WEBSITE_URL"):
            self.assertIn(name, str(caught.exception))

    def test_tests_refuse_the_real_database(self):
        settings = replace(self.settings, database_url="libsql://x.turso.io", database_token="t")
        with self.assertRaises(RuntimeError):
            config.check(settings)


class CreateAdminTest(ApiTestCase):
    def run_command(self, email: str, password: str) -> int:
        return subprocess.run(
            [sys.executable, "-m", "app.create_admin", email],
            input=password + "\n",
            text=True,
            capture_output=True,
            cwd=config.API_DIR,
            env={
                **os.environ,
                "APP_ENV": "test",
                "TURSO_DATABASE_URL": self.settings.database_url,
            },
        ).returncode

    def test_creates_an_admin_who_can_sign_in(self):
        self.assertEqual(self.run_command("Admin@example.com", PASSWORD), 0)
        answer = self.sign_in("admin@example.com")
        self.assertEqual(answer.json()["user"]["role"], "admin")

    def test_refuses_a_short_password_and_a_taken_address(self):
        self.assertEqual(self.run_command("admin@example.com", "short"), 1)
        self.make_user("asha@example.com")
        self.assertEqual(self.run_command("asha@example.com", PASSWORD), 1)
