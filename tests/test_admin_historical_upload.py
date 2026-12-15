"""Automated tests for Admin UI 3-stage historical upload, validation, identical-row confirmation, and publication."""

from datetime import date
from decimal import Decimal
from io import BytesIO
import itertools
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from openpyxl import Workbook
import pymysql
from streamlit.testing.v1 import AppTest

from src.auth.admin_actions import (
    load_upload,
    preview_upload,
    publish_upload,
    read_admin_history,
    validate_upload,
)
from src.auth.service import read_principal
from src.auth.session import AccessDenied, SESSION_KEY, establish_session
from src.database.connection import get_connection
from src.database.historical_analysis import get_historical_summary
from src.database.historical_schema import apply_historical_schema
from src.database.publication_checks import PublicationError
from tests import test_auth_mysql as authfixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name

ROOT = Path(__file__).resolve().parents[1]
_HIST_SEQ = itertools.count(1)


def historical_workbook_bytes(*, duplicates=False, all_invalid_dates=False, formula=False, batch=None):
    token = batch or uuid.uuid4().hex[:10]
    offset = Decimal(0) if batch is not None else Decimal(next(_HIST_SEQ))
    book = Workbook()
    sheet = book.active
    sheet.title = "SQLRESULT"
    sheet.append(["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman", "kota_id"])
    if all_invalid_dates:
        sheet.append([date(2022, 5, 1), date(2022, 4, 1), date(2022, 6, 1), Decimal("10000000"), f"B-{token}-1"])
        sheet.append([date(2022, 5, 1), date(2022, 8, 1), None, Decimal("15000000"), f"B-{token}-2"])
    else:
        same = [date(2022, 1, 1), date(2022, 4, 1), date(2022, 4, 15), Decimal("15000000"), f"B-{token}-DUP"]
        sheet.append(same)
        if duplicates:
            sheet.append(list(same))
        else:
            sheet.append([date(2022, 1, 1), date(2022, 4, 1), date(2022, 4, 15), Decimal("15000000"), f"B-{token}-DIFF"])
        sheet.append([date(2022, 2, 1), date(2022, 8, 1), date(2022, 7, 25), Decimal("25000000") + offset, f"B-{token}-ON"])
        sheet.append([date(2022, 3, 1), date(2022, 6, 1), None, Decimal("5000000"), f"B-{token}-INV"])
    if formula:
        sheet["D2"] = "=100+200"
    buf = BytesIO()
    book.save(buf)
    book.close()
    return buf.getvalue()


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated MySQL test DB required")
class AdminHistoricalUploadMySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = "bi_bmt_test_adm_hist_" + uuid.uuid4().hex[:18]
        create_test_database(cls.db)
        cls.factory = staticmethod(lambda: get_test_connection(database=cls.db))
        with cls.factory() as connection:
            apply_historical_schema(connection)
        cls.files = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.files.cleanup)

    @classmethod
    def tearDownClass(cls):
        name = test_database_name(cls.db)
        with get_connection(database="information_schema") as connection:
            with connection.cursor() as cursor:
                cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")

    def setUp(self):
        self.root = Path(self.files.name) / uuid.uuid4().hex
        self.root.mkdir()
        self.admin_id, self.username, self.password = authfixtures.AuthMySQLTests.user(
            SimpleNamespace(factory=self.factory), ("admin",)
        )
        self.exec_id, _, _ = authfixtures.AuthMySQLTests.user(
            SimpleNamespace(factory=self.factory), ("executive",)
        )
        self.state = {}
        establish_session(self.state, read_principal(self.admin_id, connection_factory=self.factory))
        for target in ("src.auth.service.get_connection", "src.auth.admin_actions.get_connection"):
            p = patch(target, self.factory)
            p.start()
            self.addCleanup(p.stop)

    def _meta(self, suffix=""):
        return {
            "report_name": f"Historis Selesai Uji {suffix or uuid.uuid4().hex[:6]}",
            "scope_description": "Ekspor sintetis pembiayaan selesai.",
        }

    def test_clean_historical_upload_load_preview_publish_and_immutability(self):
        body = historical_workbook_bytes(duplicates=False)
        meta = self._meta("clean")
        flow = validate_upload(
            self.state,
            "historis_clean.xlsx",
            body,
            meta,
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        self.assertTrue(flow["valid"])
        self.assertEqual(flow["dataset_kind"], "historical")
        self.assertEqual(flow["candidate"].summary["rows"], 4)
        self.assertEqual(flow["candidate"].summary["eligible"], 3)

        # Warning ack required because 1 row has missing completion date.
        with self.assertRaises(ValueError):
            load_upload(self.state, warnings_acknowledged=False)

        loaded = load_upload(self.state, warnings_acknowledged=True)
        self.assertEqual(loaded["status"], "ready")
        self.assertEqual(load_upload(self.state, warnings_acknowledged=True)["dataset_version_id"], loaded["dataset_version_id"])

        preview = preview_upload(self.state)
        self.assertTrue(preview["can_publish"])
        self.assertFalse(preview["needs_identical_confirmation"])
        self.assertEqual(preview["report_name"], meta["report_name"])

        published = publish_upload(self.state, confirmed=True)
        self.assertEqual(published["status"], "published")
        self.assertTrue(published["is_current"])

        # Executive historical page immediately reads the new publication.
        summary = get_historical_summary(connection_factory=self.factory)
        self.assertEqual(summary["publication"]["publication_id"], published["publication_id"])
        self.assertEqual((summary["contracts"], summary["on_time"], summary["late"]), (3, 1, 2))

        # Riwayat Unggahan lists the new publication with clean report_name and is_current=True.
        history = read_admin_history(self.state, kind="historical", connection_factory=self.factory)
        self.assertEqual(history["current"]["historical"]["publication_id"], published["publication_id"])
        self.assertEqual(history["current"]["historical"]["report_name"], meta["report_name"])

        # Immutability triggers remain active on fact_pembiayaan_historis.
        with self.factory() as connection:
            with connection.cursor() as cursor:
                with self.assertRaises(pymysql.MySQLError):
                    cursor.execute(
                        "UPDATE fact_pembiayaan_historis SET target_late=0 WHERE dataset_version_id=%s",
                        (loaded["dataset_version_id"],),
                    )
            connection.rollback()

    def test_blocking_zero_eligible_and_formula_are_rejected(self):
        zero_flow = validate_upload(
            self.state,
            "zero_eligible.xlsx",
            historical_workbook_bytes(all_invalid_dates=True),
            self._meta("zero"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        self.assertFalse(zero_flow["valid"])
        self.assertTrue(any(f.rule_code == "HISTORICAL_NO_ELIGIBLE_DATES" for f in zero_flow["findings"]))
        with self.assertRaises(ValueError):
            load_upload(self.state, warnings_acknowledged=True)

        formula_flow = validate_upload(
            self.state,
            "formula.xlsx",
            historical_workbook_bytes(formula=True),
            self._meta("formula"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        self.assertFalse(formula_flow["valid"])
        self.assertTrue(any(f.rule_code == "INPUT_INVALID" for f in formula_flow["findings"]))

    def test_identical_rows_confirmation_in_stage2_allows_publish(self):
        body = historical_workbook_bytes(duplicates=True)
        flow = validate_upload(
            self.state,
            "dup_stage2.xlsx",
            body,
            self._meta("dup2"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        self.assertTrue(flow["valid"])
        self.assertEqual(flow["candidate"].audit["duplicate_group_count"], 1)
        self.assertEqual(flow["candidate"].audit["publication_decision"], "awaiting_bmt_identical_rows")

        loaded = load_upload(
            self.state,
            warnings_acknowledged=True,
            identical_rows_confirmed=True,
            identical_rows_note="Dikonfirmasi BMT pada Tahap 2",
        )
        self.assertEqual(loaded["status"], "ready")
        preview = preview_upload(self.state)
        self.assertTrue(preview["can_publish"])
        self.assertFalse(preview["needs_identical_confirmation"])
        self.assertEqual(preview["audit"]["identical_rows_decision"]["source_type"], "admin_ui_confirmation")

        published = publish_upload(self.state, confirmed=True)
        self.assertTrue(published["is_current"])
        summary = get_historical_summary(connection_factory=self.factory)
        self.assertEqual(summary["publication"]["publication_id"], published["publication_id"])
        # All 3 eligible rows (including the 2 identical rows) are preserved without deduplication.
        self.assertEqual((summary["contracts"], summary["on_time"], summary["late"]), (3, 1, 2))

    def test_identical_rows_confirmation_in_stage3_records_notes_and_blocks_if_unconfirmed(self):
        body = historical_workbook_bytes(duplicates=True)
        validate_upload(
            self.state,
            "dup_stage3.xlsx",
            body,
            self._meta("dup3"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        # Load without confirming identical rows in Stage 2.
        load_upload(self.state, warnings_acknowledged=True, identical_rows_confirmed=False)
        preview = preview_upload(self.state)
        self.assertFalse(preview["can_publish"])
        self.assertTrue(preview["needs_identical_confirmation"])
        self.assertEqual(preview["publication_blocker"], "awaiting_bmt_identical_rows")

        # Must refuse publish unless identical_rows_confirmed=True.
        with self.assertRaises(ValueError):
            publish_upload(self.state, confirmed=True, identical_rows_confirmed=False)

        published = publish_upload(
            self.state,
            confirmed=True,
            identical_rows_confirmed=True,
            identical_rows_note="Konfirmasi BMT pada Tahap 3",
        )
        self.assertTrue(published["is_current"])
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT notes FROM dataset_publications WHERE publication_id=%s",
                    (published["publication_id"],),
                )
                notes = json.loads(cursor.fetchone()["notes"])
        self.assertEqual(notes["identical_rows_confirmation"]["evidence"], "Konfirmasi BMT pada Tahap 3")
        self.assertTrue(notes["identical_rows_confirmation"]["retain_all_records"])

    def test_executive_denied_and_stale_historical_preview_rejected(self):
        exec_state = {}
        establish_session(exec_state, read_principal(self.exec_id, connection_factory=self.factory))
        with self.assertRaises(AccessDenied):
            validate_upload(
                exec_state,
                "blocked.xlsx",
                historical_workbook_bytes(),
                self._meta("denied"),
                dataset_kind="historical",
                storage_root=self.root / "uploads",
            )

        validate_upload(
            self.state,
            "first.xlsx",
            historical_workbook_bytes(),
            self._meta("stale1"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        load_upload(self.state, warnings_acknowledged=True)
        preview_upload(self.state)
        stale_flow = dict(self.state["admin_workflow"])

        validate_upload(
            self.state,
            "second.xlsx",
            historical_workbook_bytes(),
            self._meta("stale2"),
            dataset_kind="historical",
            storage_root=self.root / "uploads",
        )
        load_upload(self.state, warnings_acknowledged=True)
        preview_upload(self.state)
        publish_upload(self.state, confirmed=True)

        self.state["admin_workflow"] = stale_flow
        with self.assertRaises(PublicationError) as caught:
            publish_upload(self.state, confirmed=True)
        self.assertEqual(caught.exception.code, "PREVIEW_STALE")

    def test_admin_ui_3_stage_historical_upload_flow_end_to_end(self):
        body = historical_workbook_bytes(duplicates=True)
        with patch.dict(os.environ, {"BI_BMT_UPLOAD_DIR": str(self.root / "ui-uploads")}):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
            app.session_state[SESSION_KEY] = self.state[SESSION_KEY]
            app.run()
            self.assertFalse(app.exception)

            app.button(key="admin_kind_historical").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["admin_draft"]["dataset_kind"], "historical")

            app.text_input(key="admin_report_name").set_value("Historis Selesai UI 2026").run()
            app.text_area(key="admin_scope").set_value("Uji 3 tahap UI historis").run()
            app.session_state["admin_draft"]["upload"] = ("historis_ui.xlsx", body)
            app.run()
            self.assertFalse(app.exception)

            # Stage 1 -> Stage 2
            app.button(key="admin_validate").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["admin_workflow"]["stage"], 2)
            self.assertTrue(app.button(key="admin_load").disabled)

            app.checkbox(key="admin_identical_ack").check().run()
            app.text_input(key="admin_identical_note").set_value("Konfirmasi BMT via UI").run()
            app.checkbox(key="admin_warning_ack").check().run()
            self.assertFalse(app.button(key="admin_load").disabled)

            # Stage 2 -> Load -> Stage 3
            app.button(key="admin_load").click().run()
            self.assertFalse(app.exception)
            app.button(key="admin_preview").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["admin_workflow"]["stage"], 3)
            self.assertTrue(app.button(key="admin_publish").disabled)

            app.checkbox(key="admin_publish_ack").check().run()
            self.assertFalse(app.button(key="admin_publish").disabled)
            app.button(key="admin_publish").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("Publikasi historis #" in s.value for s in app.success))

        summary = get_historical_summary(connection_factory=self.factory)
        self.assertEqual((summary["contracts"], summary["on_time"], summary["late"]), (3, 1, 2))
        history = read_admin_history(self.state, kind="historical", connection_factory=self.factory)
        self.assertEqual(history["current"]["historical"]["report_name"], "Historis Selesai UI 2026")


if __name__ == "__main__":
    unittest.main()
