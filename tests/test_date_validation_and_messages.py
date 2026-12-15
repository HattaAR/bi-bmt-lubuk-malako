"""Tests for Stage 1/2 date validations, Waktu Ekspor sync, row-level dates, and admin-friendly messages."""

from datetime import date
from decimal import Decimal
from io import BytesIO
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from openpyxl import Workbook
from streamlit.testing.v1 import AppTest

from src.auth.admin_actions import load_upload, preview_upload, publish_upload, validate_upload
from src.auth.service import read_principal
from src.auth.session import SESSION_KEY, establish_session
from src.database.connection import get_connection
from src.database.historical import load_historical
from src.database.historical_schema import apply_historical_schema
from src.etl.active_candidate import CandidateValidationError, Finding, prepare_candidate
from src.etl.historical import build_historical_findings, prepare_historical
from src.services.admin_upload import (
    MetadataValidationError,
    UploadFormatError,
    attach_metadata,
    check_upload,
    normalize_historical_metadata,
    normalize_metadata,
    validate_stage1_metadata,
)
from src.ui.admin.layout import format_finding_text
from tests import test_auth_mysql as authfixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name
from tests.test_admin_upload import metadata as base_active_metadata, reference_bytes

ROOT = Path(__file__).resolve().parents[1]
FIXED_TODAY = date(2026, 12, 15)


def _xlsx(sheets):
    book = Workbook()
    first = True
    for name, rows in sheets:
        sheet = book.active if first else book.create_sheet(title=name)
        if first:
            sheet.title = name
            first = False
        for row in rows:
            sheet.append(list(row))
    buf = BytesIO()
    book.save(buf)
    book.close()
    return buf.getvalue()


def _active_sheet_rows(realization="25-Jun-25", maturity="25-Jun-28", account="0000123"):
    headers = [
        "no_rekening", "jml_pinjaman", "saldo_nominatif", "tunggakan_pokok",
        "kolektibilitas", "tgl_realisasi", "tgl_jatuh_tempo", "kode_group1", "kode_group2",
    ]
    values = [account, "10000000.00", "8000000.00", "0.00", "L", realization, maturity, "001", "02"]
    return [headers, values]


class DateMetadataAndMessageUnitTests(unittest.TestCase):
    def _meta(self, **overrides):
        m = base_active_metadata()
        m.update(overrides)
        return m

    def test_empty_or_whitespace_report_name_rejected_for_active_and_historical(self):
        for bad_name in ("", "   ", "\t\n"):
            with self.subTest(kind="active", bad_name=bad_name):
                with self.assertRaises(MetadataValidationError) as ctx:
                    normalize_metadata(self._meta(report_name=bad_name), today=FIXED_TODAY)
                self.assertTrue(any(e["rule_code"] == "METADATA_REPORT_NAME_INVALID" for e in ctx.exception.errors))
                self.assertIn("Nama Laporan Pengenal masih kosong", str(ctx.exception))

            with self.subTest(kind="historical", bad_name=bad_name):
                with self.assertRaises(MetadataValidationError) as ctx:
                    normalize_historical_metadata({"report_name": bad_name, "scope_description": ""}, today=FIXED_TODAY)
                self.assertTrue(any(e["rule_code"] == "METADATA_REPORT_NAME_INVALID" for e in ctx.exception.errors))

    def test_future_position_date_2030_rejected_with_specific_message(self):
        with self.assertRaises(MetadataValidationError) as ctx:
            normalize_metadata(
                self._meta(position_unknown=False, position_date=date(2030, 1, 15)),
                today=FIXED_TODAY,
            )
        codes = [e["rule_code"] for e in ctx.exception.errors]
        self.assertIn("FUTURE_POSITION_DATE", codes)
        msg = str(ctx.exception)
        self.assertIn("15/01/2030", msg)
        self.assertIn("15/12/2026", msg)

    def test_future_export_date_and_future_export_month_year_rejected(self):
        with self.assertRaises(MetadataValidationError) as ctx1:
            normalize_metadata(
                self._meta(export_unknown=False, export_date=date(2027, 1, 5), export_month=1, export_year=2027),
                today=FIXED_TODAY,
            )
        self.assertTrue(any(e["rule_code"] == "FUTURE_EXPORT_DATE" for e in ctx1.exception.errors))
        self.assertIn("05/01/2027", str(ctx1.exception))

        with self.assertRaises(MetadataValidationError) as ctx2:
            normalize_metadata(
                self._meta(export_unknown=False, export_date=None, export_month=2, export_year=2027),
                today=FIXED_TODAY,
            )
        self.assertTrue(any(e["rule_code"] == "FUTURE_EXPORT_DATE" for e in ctx2.exception.errors))
        self.assertIn("Februari 2027", str(ctx2.exception))

    def test_position_date_after_export_date_and_export_period_rejected(self):
        # Exact export_date known: position 2026-07-31 > export 2026-07-24
        with self.assertRaises(MetadataValidationError) as ctx1:
            normalize_metadata(
                self._meta(
                    position_unknown=False, position_date=date(2026, 7, 31),
                    export_unknown=False, export_date=date(2026, 7, 24), export_month=7, export_year=2026,
                ),
                today=FIXED_TODAY,
            )
        self.assertTrue(any(e["rule_code"] == "POSITION_AFTER_EXPORT" for e in ctx1.exception.errors))
        self.assertIn("31/07/2026", str(ctx1.exception))
        self.assertIn("24/07/2026", str(ctx1.exception))

        # Only Bulan/Tahun export known: position 2026-08-01 > Juli 2026
        with self.assertRaises(MetadataValidationError) as ctx2:
            normalize_metadata(
                self._meta(
                    position_unknown=False, position_date=date(2026, 8, 1),
                    export_unknown=False, export_date=None, export_month=7, export_year=2026,
                ),
                today=FIXED_TODAY,
            )
        self.assertTrue(any(e["rule_code"] == "POSITION_AFTER_EXPORT" for e in ctx2.exception.errors))
        self.assertIn("Juli 2026", str(ctx2.exception))

    def test_export_full_date_mismatch_with_month_year_dropdown_rejected(self):
        with self.assertRaises(MetadataValidationError) as ctx:
            normalize_metadata(
                self._meta(
                    export_unknown=False, export_month=7, export_year=2026,
                    export_date=date(2026, 8, 10),
                ),
                today=FIXED_TODAY,
            )
        self.assertTrue(any(e["rule_code"] == "EXPORT_DATE_MISMATCH" for e in ctx.exception.errors))
        msg = str(ctx.exception)
        self.assertIn("10/08/2026", msg)
        self.assertIn("Juli 2026", msg)

    def test_valid_metadata_boundary_today_and_same_month_passes(self):
        res = validate_stage1_metadata(
            self._meta(
                position_unknown=False, position_date=FIXED_TODAY,
                export_unknown=False, export_month=12, export_year=2026, export_date=FIXED_TODAY,
            ),
            dataset_kind="active",
            today=FIXED_TODAY,
        )
        self.assertEqual(res["position_date"], "2026-12-15")
        self.assertEqual(res["export_date"], "2026-12-15")
        self.assertEqual(res["export_period_text"], "2026-12")

    def test_historical_future_realization_and_completion_2029_blocked_with_row_samples(self):
        body = _xlsx([("SQLRESULT", [
            ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
            [date(2024, 1, 1), date(2025, 1, 1), date(2024, 12, 1), Decimal("10000000")],
            [date(2029, 3, 10), date(2030, 3, 10), date(2029, 4, 1), Decimal("15000000")],
            [date(2025, 1, 1), date(2026, 1, 1), date(2029, 8, 20), Decimal("20000000")],
        ])])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hist_2029.xlsx"
            path.write_bytes(body)
            cand = prepare_historical(path, allow_sheet_fallback=True)
            findings = build_historical_findings(cand, today=FIXED_TODAY)
            f_real = next(f for f in findings if f.rule_code == "HISTORICAL_FUTURE_REALIZATION_DATE")
            f_comp = next(f for f in findings if f.rule_code == "HISTORICAL_FUTURE_COMPLETION_DATE")
            self.assertEqual(f_real.severity, "blocking")
            self.assertIn("1 baris", f_real.message)
            self.assertIn("Baris 3 (10/03/2029)", f_real.message)
            self.assertEqual(f_comp.severity, "blocking")
            self.assertIn("2 baris", f_comp.message)
            self.assertIn("Baris 3 (01/04/2029)", f_comp.message)
            self.assertIn("Baris 4 (20/08/2029)", f_comp.message)

    def test_historical_early_payoff_future_maturity_allowed_with_information_note(self):
        body = _xlsx([("SQLRESULT", [
            ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
            [date(2024, 6, 1), date(2029, 12, 31), date(2026, 7, 1), Decimal("50000000")],
        ])])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hist_early_payoff.xlsx"
            path.write_bytes(body)
            cand = prepare_historical(path, allow_sheet_fallback=True)
            self.assertEqual(cand.summary["eligible"], 1)
            self.assertEqual(cand.summary["late"], 0)
            self.assertEqual(cand.rows[0]["date_issues"], [])
            findings = build_historical_findings(cand, today=FIXED_TODAY)
            self.assertFalse(any(f.severity == "blocking" for f in findings))
            info = next(f for f in findings if f.rule_code == "HISTORICAL_EARLY_PAYOFF_FUTURE_MATURITY")
            self.assertEqual(info.severity, "information")
            self.assertIn("Baris 2", info.message)
            self.assertIn("31/12/2029", info.message)
            self.assertIn("01/07/2026", info.message)

    def test_historical_maturity_and_completion_before_realization_have_3part_row_messages(self):
        body = _xlsx([("SQLRESULT", [
            ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
            [date(2024, 1, 1), date(2025, 1, 1), date(2024, 12, 1), Decimal("10000000")],
            [date(2024, 6, 1), date(2024, 5, 1), date(2024, 4, 1), Decimal("15000000")],
        ])])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hist_order.xlsx"
            path.write_bytes(body)
            cand = prepare_historical(path, allow_sheet_fallback=True)
            findings = build_historical_findings(cand, today=FIXED_TODAY)
            mat_w = next(f for f in findings if f.rule_code == "historical_maturity_before_realization")
            comp_w = next(f for f in findings if f.rule_code == "historical_completion_before_realization")
            self.assertEqual(mat_w.severity, "warning")
            self.assertIn("Baris Excel 3", mat_w.message)
            self.assertIn("01/05/2024", mat_w.message)
            self.assertIn("Baris Excel 3", comp_w.message)
            self.assertIn("01/04/2024", comp_w.message)

    def test_active_future_realization_date_blocked_with_row_samples(self):
        body = _xlsx([("SQLRESULT", _active_sheet_rows(realization="15-Jan-29", maturity="15-Jan-30"))])
        with tempfile.TemporaryDirectory() as tmp:
            active_path = Path(tmp) / "aktif_2029.xlsx"
            ref_path = Path(tmp) / "ref.xlsx"
            active_path.write_bytes(body)
            ref_path.write_bytes(reference_bytes())
            with self.assertRaises(CandidateValidationError) as ctx:
                prepare_candidate(active_path, ref_path, today=FIXED_TODAY)
            blocker = next(f for f in ctx.exception.findings if f.rule_code == "ACTIVE_FUTURE_REALIZATION_DATE")
            self.assertEqual(blocker.severity, "blocking")
            self.assertIn("1 baris", blocker.message)
            self.assertIn("Baris 2 (15/01/2029)", blocker.message)

    def test_active_realization_after_position_date_blocked_while_future_maturity_allowed(self):
        # Future maturity 2030 is NORMAL for active contracts, while realization 2026-07-15 > position 2026-06-30 blocks!
        body = _xlsx([("SQLRESULT", _active_sheet_rows(realization="15-Jul-26", maturity="15-Jul-30"))])
        with tempfile.TemporaryDirectory() as tmp:
            active_path = Path(tmp) / "aktif_pos.xlsx"
            ref_path = Path(tmp) / "ref.xlsx"
            active_path.write_bytes(body)
            ref_path.write_bytes(reference_bytes())
            cand = prepare_candidate(active_path, ref_path, today=FIXED_TODAY)
            self.assertEqual(cand.rows[0].maturity_date, date(2030, 7, 15))
            meta_bad_pos = normalize_metadata(
                self._meta(position_unknown=False, position_date=date(2026, 6, 30)),
                today=FIXED_TODAY,
            )
            with self.assertRaises(CandidateValidationError) as ctx:
                attach_metadata(cand, meta_bad_pos, today=FIXED_TODAY)
            blocker = next(f for f in ctx.exception.findings if f.rule_code == "ACTIVE_REALIZATION_AFTER_POSITION")
            self.assertEqual(blocker.severity, "blocking")
            self.assertIn("Baris 2 (15/07/2026)", blocker.message)
            self.assertIn("30/06/2026", blocker.message)

    def test_findings_table_never_outputs_generic_blocking_text_or_raw_json(self):
        f_block = Finding("CORE_MONEY_INVALID", "blocking", "active", 4, "saldo_nominatif",
                          "Kolom saldo_nominatif pada baris Excel 4 negatif. Perbaiki angka lalu unggah ulang.", "etl_active")
        f_json = Finding("DATE_INVALID", "warning", "active", 9, "tgl_jatuh_tempo",
                         '{"reason":"Tanggal tidak valid","raw":{"value":"99-XXX-99","excel_type":1}}', "duration/model")
        txt_block = format_finding_text(f_block)
        txt_json = format_finding_text(f_json)
        self.assertNotIn("Nilai/struktur tidak memenuhi aturan validasi", txt_block)
        self.assertIn("baris Excel 4 negatif", txt_block)
        self.assertNotIn("{", txt_json)
        self.assertIn("Baris Excel 9", txt_json)
        self.assertIn("99-XXX-99", txt_json)

    def test_upload_format_errors_are_specific_for_formula_and_multisheet(self):
        formula_body = _xlsx([("SQLRESULT", [["tgl_realisasi"], ["=1+1"]])])
        with self.assertRaises(UploadFormatError) as ctx_f:
            check_upload("formula.xlsx", formula_body, dataset_kind="historical")
        self.assertEqual(ctx_f.exception.rule_code, "INPUT_INVALID")
        self.assertIn("formula Excel", str(ctx_f.exception))
        self.assertIn("Paste Values", str(ctx_f.exception))

        multi_body = _xlsx([("DataA", [["a"], [1]]), ("DataB", [["b"], [2]])])
        with self.assertRaises(UploadFormatError) as ctx_m:
            check_upload("multi.xlsx", multi_body, dataset_kind="active")
        self.assertIn("DataA, DataB", str(ctx_m.exception))
        self.assertIn("SQLRESULT", str(ctx_m.exception))


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated MySQL test DB required")
class DateValidationMySQLAndUITests(unittest.TestCase):
    def _create_isolated_db(self):
        db = "bi_bmt_test_dates_" + uuid.uuid4().hex[:18]
        create_test_database(db)
        factory = lambda: get_test_connection(database=db)
        with factory() as conn:
            apply_historical_schema(conn)

        def cleanup():
            name = test_database_name(db)
            with get_connection(database="information_schema") as conn:
                with conn.cursor() as cur:
                    cur.execute(f"DROP DATABASE IF EXISTS `{name}`")

        self.addCleanup(cleanup)
        return factory

    def _admin_session(self, factory):
        actor, _, _ = authfixtures.AuthMySQLTests.user(SimpleNamespace(factory=factory), ("admin",))
        state = {}
        establish_session(state, read_principal(actor, connection_factory=factory))
        return actor, state

    def test_validate_upload_blocks_future_historical_2029_and_allows_early_payoff_end_to_end(self):
        factory = self._create_isolated_db()
        admin_id, state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                # 1) Future historical 2029 -> blocked by validate_upload AND load_historical!
                future_body = _xlsx([("SQLRESULT", [
                    ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
                    [date(2029, 2, 1), date(2030, 2, 1), date(2029, 5, 1), Decimal("10000000")],
                ])])
                flow_bad = validate_upload(
                    state, "hist_2029.xlsx", future_body,
                    {"report_name": "Historis 2029", "scope_description": "Uji tanggal masa depan"},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory, today=FIXED_TODAY,
                )
                self.assertFalse(flow_bad["valid"])
                self.assertTrue(any(f.rule_code == "HISTORICAL_FUTURE_REALIZATION_DATE" for f in flow_bad["findings"]))
                self.assertTrue(any(f.rule_code == "HISTORICAL_FUTURE_COMPLETION_DATE" for f in flow_bad["findings"]))
                with self.assertRaises(ValueError):
                    load_historical(flow_bad["candidate"], admin_id=admin_id, connection_factory=factory, today=FIXED_TODAY)

                # 2) Early payoff (maturity 2029, completed 2026-07-01 <= today) -> allowed & published!
                early_body = _xlsx([("SQLRESULT", [
                    ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
                    [date(2024, 6, 1), date(2029, 12, 31), date(2026, 7, 1), Decimal("25000000")],
                ])])
                flow_ok = validate_upload(
                    state, "hist_lunas_cepat.xlsx", early_body,
                    {"report_name": "Historis Lunas Dipercepat", "scope_description": ""},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory, today=FIXED_TODAY,
                )
                self.assertTrue(flow_ok["valid"])
                self.assertTrue(any(
                    f.rule_code == "HISTORICAL_EARLY_PAYOFF_FUTURE_MATURITY" and f.severity == "information"
                    for f in flow_ok["findings"]
                ))
                load_upload(state, warnings_acknowledged=False, connection_factory=factory)
                preview = preview_upload(state, connection_factory=factory)
                self.assertTrue(preview["can_publish"])
                pub = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub["is_current"])

    def test_validate_upload_blocks_active_realization_after_position_date(self):
        factory = self._create_isolated_db()
        _, state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref_file = root / "ref.xlsx"
            ref_file.write_bytes(reference_bytes())
            body = _xlsx([("SQLRESULT", _active_sheet_rows(realization="15-Jul-26", maturity="15-Jul-30"))])
            meta = base_active_metadata()
            meta.update(report_name="Aktif Posisi Juni", position_unknown=False, position_date=date(2026, 6, 30))
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                flow = validate_upload(
                    state, "aktif_juni.xlsx", body, meta,
                    reference_path=ref_file, storage_root=root / "uploads",
                    connection_factory=factory, today=FIXED_TODAY,
                )
                self.assertFalse(flow["valid"])
                self.assertTrue(any(f.rule_code == "ACTIVE_REALIZATION_AFTER_POSITION" for f in flow["findings"]))
                self.assertIsNotNone(flow.get("column_mapping"))

    def test_stage1_ui_shows_inline_errors_before_stage2_for_empty_name_2030_position_and_export_mismatch(self):
        factory = self._create_isolated_db()
        _, state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref_file = root / "ref.xlsx"
            ref_file.write_bytes(reference_bytes())
            body = _xlsx([("SQLRESULT", _active_sheet_rows())])
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory), \
                 patch.dict(os.environ, {"BI_BMT_REFERENCE_FILE": str(ref_file), "BI_BMT_UPLOAD_DIR": str(root / "ui")}), \
                 patch("src.ui.admin.upload.validate_upload") as mocked_validate:
                app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=25)
                app.session_state[SESSION_KEY] = state[SESSION_KEY]
                # Empty report name + future position date 2030 + mismatched export period/date!
                app.session_state["admin_draft"] = {
                    "dataset_kind": "active",
                    "report_name": "   ",
                    "scope_description": "Cakupan uji",
                    "position_unknown": False,
                    "position_date": date(2030, 1, 15),
                    "export_unknown": False,
                    "export_month": 7,
                    "export_year": 2026,
                    "export_date": date(2026, 8, 10),
                    "upload": ("aktif_ui.xlsx", body),
                }
                app.run()
                self.assertFalse(app.exception)

                app.button(key="admin_validate").click().run()
                self.assertFalse(app.exception)
                # Must remain on Stage 1 and NOT call validate_upload!
                self.assertEqual(app.session_state["admin_workflow"]["stage"], 1)
                self.assertEqual(mocked_validate.call_count, 0)
                errors = [e.value for e in app.error]
                self.assertTrue(any("Nama Laporan Pengenal masih kosong" in m for m in errors))
                self.assertTrue(any("15/01/2030" in m for m in errors))
                self.assertTrue(any("10/08/2026" in m and "Juli 2026" in m for m in errors))


if __name__ == "__main__":
    unittest.main()
