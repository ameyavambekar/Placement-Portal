"""The simplest test: copy this one to start a new file."""

from .support import ApiTestCase


class HealthTest(ApiTestCase):
    def test_api_and_database_are_up(self):
        answer = self.get("health")
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.json(), {"api": "ok", "database": "ok"})
