import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class LoginPresentationTests(unittest.TestCase):
    def test_anonymous_login_renders_three_static_cards_without_database(self):
        with patch("src.auth.service.get_connection", side_effect=AssertionError("Anonymous DB access")) as database:
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Masuk ke BI BMT")
        self.assertEqual([widget.label for widget in app.text_input], ["Username", "Password"])
        self.assertEqual(app.text_input[1].proto.type, 1)
        self.assertEqual(len(app.form_submit_button), 1)
        database.assert_not_called()
        html = "\n".join(element.value for element in app.get("html"))
        self.assertEqual(html.count('data-illustration-card="'), 3)
        self.assertIn("Contoh visualisasi", html)
        self.assertEqual(html.count("Informasi pembiayaan untuk mendukung keputusan pimpinan."), 1)
        self.assertTrue("Akses informasi pembiayaan sesuai kewenangan Anda." not in html)
        self.assertTrue('<div class="bmt-login-showcase-copy"' not in html)
        for weight in ("59,35%", "35,61%", "2,97%", "2,08%"):
            self.assertIn(weight, html)
        for forbidden in ("Rp", "427", "6497629974", "9654562435"):
            # Check the illustration only, not percentage-based CSS layout rules.
            artwork = next(element.value for element in app.get("html") if 'data-illustration-card=' in element.value)
            self.assertNotIn(forbidden, artwork)


if __name__ == "__main__":
    unittest.main()
