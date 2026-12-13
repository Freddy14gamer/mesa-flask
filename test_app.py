import tempfile
import unittest
from pathlib import Path

from app import create_app


class QueueTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.time = 0
        self.client = create_app(Path(directory.name) / "demo.db", lambda: self.time).test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            self.auth = {"token": session["token"]}

    def add(self, summary, priority):
        return self.client.post("/tickets", data=dict(self.auth, summary=summary, priority=priority))

    def test_old_low_priority_overtakes_new_urgent(self):
        self.add("Impresora", 1)
        self.time += 9 * 3600
        self.add("Router", 3)
        page = self.client.get("/").text
        self.assertLess(page.index("Impresora"), page.index("Router"))

    def test_close_once(self):
        self.assertEqual(self.add("Teclado", 2).status_code, 303)
        self.time += 120
        for status in (303, 409):
            self.assertEqual(self.client.post("/tickets/1/resolve", data=self.auth).status_code, status)
        self.assertIn("2 min", self.client.get("/").text)

    def test_invalid_data(self):
        self.assertEqual(self.add(" ", 1).status_code, 400)
        self.assertEqual(self.add("Red", 4).status_code, 400)
        self.assertEqual(self.client.post("/tickets").status_code, 403)

    def test_content_is_escaped(self):
        self.add("<b>prueba</b>", 1)
        self.assertIn("&lt;b&gt;", self.client.get("/").text)
