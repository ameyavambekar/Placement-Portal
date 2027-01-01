"""Shared by the tests: each test gets its own empty database and outbox."""

import re
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app import accounts, db
from app.config import Settings
from app.main import create_app

PASSWORD = "correct horse battery"


class ApiTestCase(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = Settings(
            environment="test",
            database_url=str(Path(folder.name) / "test.db"),
            database_token="",
            website_url="http://website.test",
            email_backend="outbox",
            email_from="test@example.com",
            outbox_dir=Path(folder.name) / "outbox",
            smtp_host="",
            smtp_port=587,
            smtp_username="",
            smtp_password="",
        )
        self.start()

    def start(self, **changes) -> None:
        self.settings = replace(self.settings, **changes)
        self.api = TestClient(create_app(self.settings))
        self.api.__enter__()
        self.addCleanup(self.api.__exit__, None, None, None)

    def post(self, path: str, session: str | None = None, **data):
        return self.api.post(f"/v1/auth/{path}", json=data, headers=bearer(session))

    def get(self, path: str, token: str | None = None):
        return self.api.get(f"/v1/{path}", headers=bearer(token))

    def sql(self, query: str, *values) -> list:
        conn = db.connect(self.settings)
        try:
            return conn.execute(query, values).fetchall()
        finally:
            conn.close()

    def emails(self, to: str) -> list[dict]:
        sent = []
        for file in sorted(self.settings.outbox_dir.glob("*.txt")):
            head, text = file.read_text(encoding="utf-8").split("\n\n", 1)
            sent.append({**dict(line.split(": ", 1) for line in head.splitlines()), "text": text})
        return [email for email in sent if email["To"] == to]

    def link_token(self, to: str) -> str:
        """The token in the newest email to this address."""
        return re.search(r"token=(\S+)", self.emails(to)[-1]["text"])[1]

    def register(self, email: str, role: str = "graduate", password: str = PASSWORD):
        return self.post("register", email=email, role=role, password=password)

    def make_user(self, email: str, role: str = "graduate") -> None:
        if role == "admin":
            conn = db.connect(self.settings)
            try:
                self.assertTrue(accounts.create_admin(conn, email, PASSWORD))
            finally:
                conn.close()
            return
        self.assertEqual(self.register(email, role).status_code, 202)
        answer = self.post("confirm-email", token=self.link_token(email))
        self.assertEqual(answer.status_code, 200)

    def sign_in(self, email: str, password: str = PASSWORD):
        return self.post("sign-in", email=email, password=password)

    def session(self, email: str, role: str = "graduate") -> str:
        self.make_user(email, role)
        return self.sign_in(email).json()["token"]

    def assert_error(self, answer, status: int, code: str) -> dict:
        self.assertEqual(answer.status_code, status, answer.text)
        error = answer.json()["error"]
        self.assertEqual(error["code"], code)
        self.assertEqual(set(error), {"code", "message", "fields"})
        return error


def bearer(token: str | None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"} if token else {}
