"""UI/UX polish, disabled-hint, CSS consistency, and responsive rules tests for Admin Panel."""

from datetime import date
import os
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from streamlit.testing.v1 import AppTest

from src.auth.service import read_principal
from src.auth.session import SESSION_KEY, establish_session
from src.database.connection import get_connection
from src.database.historical_schema import apply_historical_schema
from tests import test_auth_mysql as authfixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name
from tests.test_admin_upload import metadata as base_active_metadata, reference_bytes, workbook_bytes

ROOT = Path(__file__).resolve().parents[1]


class AdminCSSConsistencyAndIsolationTests(unittest.TestCase):
    ADMIN_CSS_FILES = (
        ROOT / "assets/css/admin_modern_shell.css",
        ROOT / "assets/css/admin_upload_redesign.css",
        ROOT / "assets/css/admin_history.css",
        ROOT / "assets/css/admin_users.css",
    )

    def test_admin_css_uses_emerald_primary_no_10px_and_has_responsive_breakpoints(self):
        for css_path in self.ADMIN_CSS_FILES:
            text = css_path.read_text(encoding="utf-8")
            with self.subTest(file=css_path.name):
                self.assertIn("#145844", text)
                self.assertNotIn("#16776b", text)
                self.assertIsNone(re.search(r"font-size\s*:\s*10px\b", text))
                self.assertIn("max-width:1024px", text.replace(" ", ""))
                self.assertIn("max-width:768px", text.replace(" ", ""))

    def test_admin_css_rules_remain_scoped_to_admin_containers(self):
        # Ensure none of the redesigned admin CSS files leak unscoped global selectors
        # that could affect Login or Executive pages.
        for css_path in self.ADMIN_CSS_FILES:
            text = re.sub(r"/\*.*?\*/", "", css_path.read_text(encoding="utf-8"), flags=re.S)
            for line in text.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith(("@", "}", "--", "from", "to")) or "{" not in stripped:
                    continue
                selector = stripped.split("{", 1)[0].strip()
                if not selector or selector.startswith("from") or selector.startswith("to"):
                    continue
                with self.subTest(file=css_path.name, selector=selector):
                    self.assertTrue(
                        any(token in selector for token in (
                            ".st-key-admin_",
                            ".st-key-ah_",
                            ".st-key-au_",
                            ".bmt-table-hint:has(+ .ah-scroll)",
                        )),
                        f"Unscoped selector in {css_path.name}: {selector}",
                    )


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated MySQL test DB required")
class AdminPanelUIInteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = "bi_bmt_test_admui_" + uuid.uuid4().hex[:18]
        create_test_database(cls.db)
        cls.factory = staticmethod(lambda: get_test_connection(database=cls.db))
        with cls.factory() as conn:
            apply_historical_schema(conn)
        cls.files = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.files.cleanup)

    @classmethod
    def tearDownClass(cls):
        name = test_database_name(cls.db)
        with get_connection(database="information_schema") as conn:
            with conn.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS `{name}`")

    def setUp(self):
        self.root = Path(self.files.name) / uuid.uuid4().hex
        self.root.mkdir()
        self.ref = self.root / "ref.xlsx"
        self.ref.write_bytes(reference_bytes())
        self.admin_id, _, _ = authfixtures.AuthMySQLTests.user(SimpleNamespace(factory=self.factory), ("admin",))
        self.state = {}
        establish_session(self.state, read_principal(self.admin_id, connection_factory=self.factory))
        for target in ("src.auth.service.get_connection", "src.auth.admin_actions.get_connection"):
            p = patch(target, self.factory)
            p.start()
            self.addCleanup(p.stop)

    def test_upload_stage1_2_3_hints_live_date_warnings_and_navigation(self):
        body = workbook_bytes()
        with patch.dict(os.environ, {"BI_BMT_REFERENCE_FILE": str(self.ref), "BI_BMT_UPLOAD_DIR": str(self.root / "uploads")}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
            app.session_state[SESSION_KEY] = self.state[SESSION_KEY]
            app.run()
            self.assertFalse(app.exception)

            # Stage 1 without file: button disabled + clear disabled-reason hint & PNM example wording.
            self.assertTrue(app.button(key="admin_validate").disabled)
            all_html = "\n".join(el.body for el in app.get("html"))
            self.assertIn("Pilih berkas Excel (.xls atau .xlsx) terlebih dahulu", all_html)
            self.assertIn("Contoh ekspor PNM: 1.XLS", app.button(key="admin_kind_active").label)
            self.assertIn("Contoh ekspor PNM: SQLRESULT.XLS", app.button(key="admin_kind_historical").label)

            # Live inline warnings on mismatched export date & future position date 2030 via real widget interactions!
            app.checkbox(key="admin_export_unknown").uncheck().run()
            app.selectbox(key="admin_export_month").select(7).run()
            app.number_input(key="admin_export_year").set_value(2026).run()
            app.date_input(key="admin_export_date").set_value(date(2026, 8, 5)).run()
            app.checkbox(key="admin_position_unknown").uncheck().run()
            app.date_input(key="admin_position_date").set_value(date(2030, 1, 10)).run()
            self.assertFalse(app.exception)
            warn_html = "\n".join(el.body for el in app.get("html"))
            self.assertIn("adm-inline-warn", warn_html)
            self.assertIn("tidak cocok dengan Juli 2026", warn_html)
            self.assertIn("10/01/2030", warn_html)

            # Valid metadata -> Stage 2 shows findings summary pills & disabled-reason hint before ack.
            app.checkbox(key="admin_export_unknown").check().run()
            app.checkbox(key="admin_position_unknown").check().run()
            app.text_input(key="admin_report_name").set_value("Laporan Polish Tahap 3").run()
            app.text_area(key="admin_scope").set_value("Cakupan uji polish").run()
            app.session_state["admin_draft"]["upload"] = ("laporan_polish.xlsx", body)
            app.run()
            app.button(key="admin_validate").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["admin_workflow"]["stage"], 2)
            self.assertTrue(app.button(key="admin_load").disabled)
            stage2_html = "\n".join(el.body for el in app.get("html"))
            self.assertIn("adm-summary-pills", stage2_html)
            self.assertIn("Tombol Muat Kandidat nonaktif", stage2_html)

            # Acknowledge warning -> load -> Stage 3 shows disabled-reason hint before publish ack.
            app.checkbox(key="admin_warning_ack").check().run()
            self.assertFalse(app.button(key="admin_load").disabled)
            app.button(key="admin_load").click().run()
            app.button(key="admin_preview").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["admin_workflow"]["stage"], 3)
            self.assertTrue(app.button(key="admin_publish").disabled)
            stage3_html = "\n".join(el.body for el in app.get("html"))
            self.assertIn("Tombol Terbitkan nonaktif", stage3_html)

            # Check publish confirmation -> button active -> publish cleanly!
            app.checkbox(key="admin_publish_ack").check().run()
            self.assertFalse(app.button(key="admin_publish").disabled)
            app.button(key="admin_publish").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Publikasi #" in s.value for s in app.success))

    def test_history_and_users_pages_render_and_reset_filters_cleanly(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
        app.session_state[SESSION_KEY] = self.state[SESSION_KEY]
        app.run()

        # Riwayat Unggahan
        app.switch_page("pages/admin/history.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.button(key="ah_reset").label, "Reset filter")
        app.text_input(key="ah_search").set_value("cari_uji").run()
        app.button(key="ah_reset").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["ah_search"], "")

        # Manajemen Pengguna
        app.switch_page("pages/admin/users.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.button(key="au_reset").label, "Reset filter")
        self.assertEqual(app.button(key="au_open_create").label, "Tambah Pengguna")
        app.text_input(key="au_search").set_value("admin").run()
        app.button(key="au_reset").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["au_search"], "")


if __name__ == "__main__":
    unittest.main()
