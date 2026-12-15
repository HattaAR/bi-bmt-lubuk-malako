"""Tests for flexible filenames/sheets, 3-tier columns, SQLRESULT1 fallback, and duplicate detection."""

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

from src.auth.admin_actions import load_upload, preview_upload, publish_upload, validate_upload
from src.auth.service import read_principal
from src.auth.session import establish_session
from src.database.connection import get_connection
from src.database.historical_analysis import get_historical_summary
from src.database.historical_schema import apply_historical_schema
from src.etl.active_candidate import prepare_candidate
from src.etl.historical import build_historical_findings, prepare_historical
from src.etl.validate_active import MissingRequiredColumnsError
from src.services.admin_upload import check_upload
from tests import test_auth_mysql as authfixtures
from tests.mysql_support import create_test_database, get_test_connection, test_database_name
from tests.synthetic_xls import workbook_bytes as xls_workbook_bytes
from tests.test_admin_upload import metadata as active_metadata, reference_bytes


def _active_meta(report_name):
    values = active_metadata()
    values["report_name"] = report_name
    return values


def _make_xlsx(sheets):
    """Build an .xlsx bytes payload from a list of (sheet_name, rows_2d)."""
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


def _minimal_active_headers_and_row(*, account="0000123", outstanding="80.05", arrears="10.00",
                                    extra_cols=None, include_optional=False):
    row = {
        "no_rekening": account,
        "jml_pinjaman": "100.10",
        "saldo_nominatif": outstanding,
        "tunggakan_pokok": arrears,
        "kolektibilitas": "L",
        "tgl_realisasi": "25-Jun-25",
        "tgl_jatuh_tempo": "25-Jun-26",
        "kode_group1": "001",
        "kode_group2": "02",
    }
    if include_optional:
        row.update({
            "sisa_margin": "5.00",
            "bi_margin": "0.12",
            "bi_jangka_waktu": 12,
            "angsuran_pokok": "10.00",
            "satuan_waktu_angsuran": "01",
            "akad": 1,
            "jenis_pinjaman": "01",
            "type_pinjaman": "02",
        })
    if extra_cols:
        row.update(extra_cols)
    return list(row.keys()), list(row.values())


class UploadFlexibilityUnitTests(unittest.TestCase):
    def test_arbitrary_filenames_xls_and_xlsx_accepted(self):
        headers, values = _minimal_active_headers_and_row(include_optional=True)
        xlsx_body = _make_xlsx([("Laporan_Aktif", [headers, values])])
        xls_body = xls_workbook_bytes("PortofolioJuli", [headers, values])
        self.assertEqual(check_upload("Laporan_Portofolio_Juli_2026_Final.xlsx", xlsx_body), "Laporan_Portofolio_Juli_2026_Final.xlsx")
        self.assertEqual(check_upload("data bmt revisi.xls", xls_body), "data bmt revisi.xls")

    def test_active_single_sheet_fallback_emits_information_and_rejects_multi_unknown_sheets(self):
        headers, values = _minimal_active_headers_and_row(include_optional=True)
        single = _make_xlsx([("DataAktifBMT", [headers, values])])
        multi = _make_xlsx([("Sheet1", [headers, values]), ("Sheet2", [["info"], ["x"]])])
        with self.assertRaises(ValueError):
            check_upload("multi_unknown.xlsx", multi, dataset_kind="active")
        with tempfile.TemporaryDirectory() as tmp:
            active_path = Path(tmp) / "rekap_juli.xlsx"
            ref_path = Path(tmp) / "kamus_bebas.xlsx"
            active_path.write_bytes(single)
            ref_path.write_bytes(reference_bytes())
            candidate = prepare_candidate(active_path, ref_path, allow_sheet_fallback=True)
            self.assertEqual(candidate.active_source.sheet, "DataAktifBMT")
            self.assertTrue(any(
                f.rule_code == "ACTIVE_SHEET_FALLBACK" and f.severity == "information"
                for f in candidate.findings
            ))

    def test_historical_first_sheet_fallback_emits_information(self):
        body = _make_xlsx([
            ("RekapSelesai", [
                ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
                [date(2023, 1, 1), date(2023, 7, 1), date(2023, 7, 10), Decimal("15000000")],
            ]),
            ("Catatan", [["ket"], ["tidak dibaca"]]),
        ])
        self.assertEqual(check_upload("riwayat_bebas.xlsx", body, dataset_kind="historical"), "riwayat_bebas.xlsx")
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "riwayat_bebas.xlsx"
            hist_path.write_bytes(body)
            candidate = prepare_historical(hist_path, allow_sheet_fallback=True)
            self.assertEqual(candidate.source.sheet, "RekapSelesai")
            self.assertTrue(candidate.sheet_fallback)
            findings = build_historical_findings(candidate)
            self.assertTrue(any(
                f.rule_code == "HISTORICAL_SHEET_FALLBACK" and f.severity == "information"
                for f in findings
            ))

    def test_header_normalization_and_aliases(self):
        headers = [
            " No Rekening ", "PLAFON", "SISA-POKOK", "tunggakan_pokok", "KOL",
            "Tanggal Realisasi", "tgl_jth_tempo", "Kode Marketing", "Kode Sektor",
            "Tenor",
        ]
        values = ["0000999", "200.00", "150.00", "25.00", "KL", "25-Jun-25", "25-Jun-26", "001", "02", 12]
        body = _make_xlsx([("DataAlias", [headers, values])])
        with tempfile.TemporaryDirectory() as tmp:
            active_path = Path(tmp) / "alias.xlsx"
            ref_path = Path(tmp) / "ref.xlsx"
            active_path.write_bytes(body)
            ref_path.write_bytes(reference_bytes())
            candidate = prepare_candidate(active_path, ref_path, allow_sheet_fallback=True)
            self.assertEqual(candidate.rows[0].account_number, "0000999")
            self.assertEqual(candidate.rows[0].category, "KL")
            self.assertEqual(candidate.rows[0].optional["recorded_tenor"], Decimal("12"))
            mapped_map = {r["canonical"]: r["source_header"] for r in candidate.column_mapping["rows"]}
            self.assertEqual(mapped_map["no_rekening"], "No Rekening")
            self.assertEqual(mapped_map["saldo_nominatif"], "SISA-POKOK")
            self.assertEqual(mapped_map["bi_jangka_waktu"], "Tenor")

    def test_active_3tier_columns_non_analytic_ignored_optional_warns_once_and_missing_required_blocks(self):
        # 1) Non-analytic privacy cols ignored silently; missing optional cols warn once per column.
        headers, values = _minimal_active_headers_and_row(
            include_optional=False,
            extra_cols={
                "nama_nasabah": "Budi", "alamat": "Jl. Merdeka", "nik": "1301010101010001",
                "no_hp": "081234567890", "catatan_cabang": "internal",
            },
        )
        body = _make_xlsx([("SQLRESULT", [headers, values])])
        with tempfile.TemporaryDirectory() as tmp:
            active_path = Path(tmp) / "stripped.xlsx"
            ref_path = Path(tmp) / "ref.xlsx"
            active_path.write_bytes(body)
            ref_path.write_bytes(reference_bytes())
            candidate = prepare_candidate(active_path, ref_path, allow_sheet_fallback=True)
            self.assertEqual(candidate.column_mapping["ignored_count"], 5)
            self.assertEqual(candidate.column_mapping["missing_required"], [])
            opt_warnings = [f for f in candidate.findings if f.rule_code == "OPTIONAL_COLUMN_MISSING"]
            self.assertEqual(len(opt_warnings), 8)
            self.assertFalse(any(f.rule_code == "OPTIONAL_NUMBER_INVALID" for f in candidate.findings))
            self.assertIsNone(candidate.rows[0].optional["recorded_tenor"])
            self.assertIsNone(candidate.rows[0].optional["remaining_margin"])
            self.assertIsNone(candidate.rows[0].source_installment_principal)

            # 2) Missing required columns raises MissingRequiredColumnsError with mapping details.
            bad_headers = [h for h in headers if h not in ("saldo_nominatif", "kolektibilitas")]
            bad_values = [v for h, v in zip(headers, values) if h not in ("saldo_nominatif", "kolektibilitas")]
            bad_path = Path(tmp) / "missing_req.xlsx"
            bad_path.write_bytes(_make_xlsx([("SQLRESULT", [bad_headers, bad_values])]))
            with self.assertRaises(MissingRequiredColumnsError) as caught:
                prepare_candidate(bad_path, ref_path, allow_sheet_fallback=True)
            self.assertEqual(caught.exception.missing_columns, ("kolektibilitas", "saldo_nominatif"))
            statuses = {r["canonical"]: r["status"] for r in caught.exception.column_mapping["rows"]}
            self.assertEqual(statuses["saldo_nominatif"], "required_missing")
            self.assertEqual(statuses["kolektibilitas"], "required_missing")

    def test_historical_3tier_optional_missing_privacy_ignored_and_required_missing_blocks(self):
        body = _make_xlsx([("DataHist", [
            ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "nama_nasabah", "no_hp"],
            [date(2023, 1, 1), date(2023, 7, 1), date(2023, 6, 20), "Siti", "08120000"],
            [date(2023, 2, 1), date(2023, 8, 1), date(2023, 8, 15), "Ahmad", "08130000"],
        ])])
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "hist_minimal.xlsx"
            hist_path.write_bytes(body)
            candidate = prepare_historical(hist_path, allow_sheet_fallback=True)
            self.assertEqual(candidate.column_mapping["ignored_count"], 2)
            self.assertEqual(candidate.summary["eligible"], 2)
            self.assertEqual(candidate.summary["late"], 1)
            self.assertTrue(all(r["original_principal"] is None for r in candidate.rows))
            findings = build_historical_findings(candidate)
            opt_warns = [f for f in findings if f.rule_code == "OPTIONAL_COLUMN_MISSING"]
            self.assertEqual(len(opt_warns), 1)
            self.assertEqual(opt_warns[0].field_name, "jml_pinjaman")
            self.assertFalse(any(f.rule_code == "historical_invalid_nominal" for f in findings))

            bad_path = Path(tmp) / "hist_missing_req.xlsx"
            bad_path.write_bytes(_make_xlsx([("DataHist", [
                ["tgl_realisasi", "tgl_jatuh_tempo", "jml_pinjaman"],
                [date(2023, 1, 1), date(2023, 7, 1), Decimal("10000000")],
            ])]))
            with self.assertRaises(MissingRequiredColumnsError) as caught:
                prepare_historical(bad_path, allow_sheet_fallback=True)
            self.assertEqual(caught.exception.missing_columns, ("tgl_akhir_trans",))

    def test_inline_sqlresult1_and_raw_code_fallback(self):
        headers, values = _minimal_active_headers_and_row(include_optional=True)
        ref_headers = ["kode_group1", "deskripsi_group1", "kode_group2", "deskripsi_group2"]
        ref_values = ["001", "Marketing Inline", "02", "Sektor Inline"]
        inline_body = _make_xlsx([
            ("SQLRESULT", [headers, values]),
            ("SQLRESULT1", [ref_headers, ref_values]),
        ])
        no_ref_body = _make_xlsx([("PortofolioTunggal", [headers, values])])
        with tempfile.TemporaryDirectory() as tmp:
            inline_path = Path(tmp) / "with_inline.xlsx"
            inline_path.write_bytes(inline_body)
            cand_inline = prepare_candidate(
                inline_path, None, allow_sheet_fallback=True, allow_missing_reference=True
            )
            self.assertEqual(cand_inline.reference_mode, "inline_sheet")
            self.assertEqual(cand_inline.marketing, {"001": "Marketing Inline"})
            self.assertEqual(cand_inline.sectors, {"02": "Sektor Inline"})

            no_ref_path = Path(tmp) / "no_ref.xlsx"
            no_ref_path.write_bytes(no_ref_body)
            cand_raw = prepare_candidate(
                no_ref_path, None, allow_sheet_fallback=True, allow_missing_reference=True
            )
            self.assertEqual(cand_raw.reference_mode, "raw_code_fallback")
            self.assertEqual(cand_raw.marketing, {})
            self.assertTrue(any(
                f.rule_code == "REFERENCE_DICTIONARY_UNAVAILABLE" and f.severity == "warning"
                for f in cand_raw.findings
            ))


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated MySQL test DB required")
class UploadFlexibilityAndDuplicateMySQLTests(unittest.TestCase):
    def _create_isolated_db(self):
        db = "bi_bmt_test_flex_" + uuid.uuid4().hex[:18]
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
        return state

    def test_active_db_reference_fallback_optional_null_dashboard_and_duplicates(self):
        factory = self._create_isolated_db()
        state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref_file = root / "kamus.xlsx"
            ref_file.write_bytes(reference_bytes())

            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                # 1) Publish v1 with full optional columns and external dictionary.
                h1, v1 = _minimal_active_headers_and_row(
                    account="0000101", outstanding="10000000.00", arrears="2000000.00",
                    include_optional=True, extra_cols={"nama_nasabah": "Nasabah Rahasia"},
                )
                body_v1 = _make_xlsx([("SQLRESULT", [h1, v1])])
                flow1 = validate_upload(
                    state, "ekspor_awal_bebas.xlsx", body_v1,
                    _active_meta("Aktif V1"),
                    reference_path=ref_file, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertTrue(flow1["valid"])
                load_upload(state, warnings_acknowledged=True, connection_factory=factory)
                preview_upload(state, connection_factory=factory)
                pub1 = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub1["is_current"])

                # 2) Re-upload exact same analytic content with a different filename and privacy column stripped -> BLOCKING current!
                h1_clean, v1_clean = _minimal_active_headers_and_row(
                    account="0000101", outstanding="10000000.00", arrears="2000000.00",
                    include_optional=True,
                )
                dup_current_body = _make_xlsx([("SheetLain", [h1_clean, v1_clean])])
                flow_dup_curr = validate_upload(
                    state, "nama_file_berbeda_sama_persis.xlsx", dup_current_body,
                    _active_meta("Aktif Duplikat Tayang"),
                    reference_path=ref_file, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertFalse(flow_dup_curr["valid"])
                self.assertTrue(any(
                    f.rule_code == "DUPLICATE_CURRENT_PUBLICATION" and f.severity == "blocking"
                    for f in flow_dup_curr["findings"]
                ))

                # 3) Upload v2 with +1 rupiah change, single non-SQLRESULT sheet, NO SQLRESULT1 (DB fallback),
                #    NO optional columns (bi_jangka_waktu/sisa_margin/angsuran_pokok all NULL), + extra privacy cols.
                h2, v2 = _minimal_active_headers_and_row(
                    account="0000101", outstanding="10000001.00", arrears="2000000.00",
                    include_optional=False, extra_cols={"nik": "130101", "no_hp": "0812"},
                )
                body_v2 = _make_xlsx([("PortofolioAgustus", [h2, v2])])
                flow2 = validate_upload(
                    state, "aktif_minimal_agustus.xlsx", body_v2,
                    _active_meta("Aktif V2 Minimal"),
                    reference_path=False, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertTrue(flow2["valid"])
                self.assertEqual(flow2["candidate"].reference_mode, "db_fallback")
                self.assertEqual(flow2["candidate"].marketing, {"001": "Petugas A"})
                self.assertEqual(flow2["candidate"].sectors, {"02": "Perdagangan"})
                rules2 = {f.rule_code for f in flow2["findings"]}
                self.assertIn("ACTIVE_SHEET_FALLBACK", rules2)
                self.assertIn("REFERENCE_DICTIONARY_FALLBACK_DB", rules2)
                self.assertIn("OPTIONAL_COLUMN_MISSING", rules2)

                load_upload(state, warnings_acknowledged=True, connection_factory=factory)
                preview2 = preview_upload(state, connection_factory=factory)
                self.assertTrue(preview2["can_publish"])
                pub2 = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub2["is_current"])

                # 4) Dashboard NULL-safety check on published all-NULL optional columns (Tenor tercatat & Monitoring).
                from src.database.concentration_analysis import get_concentration_analysis
                from src.database.monitoring import get_monitoring
                from src.ui.executive.concentration_analysis import ranking_html
                conc = get_concentration_analysis(connection_factory=factory)
                self.assertEqual(conc["totals"]["contracts"], 1)
                tenor_html = ranking_html(conc, "tenor", "arrears", "desc")
                self.assertIn("Tenor tidak diketahui / tidak valid", tenor_html)
                mon = get_monitoring(connection_factory=factory)
                self.assertEqual(mon["summary"]["contracts"], 1)

                # 5) Re-upload v1 content now that v2 is live -> BLOCKING previous (directs to Rollback)!
                flow_dup_old = validate_upload(
                    state, "unggah_ulang_v1.xlsx", body_v1,
                    _active_meta("Aktif Duplikat Lama"),
                    reference_path=ref_file, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertFalse(flow_dup_old["valid"])
                dup_old_finding = next(
                    f for f in flow_dup_old["findings"]
                    if f.rule_code == "DUPLICATE_HISTORICAL_PUBLICATION" and f.severity == "blocking"
                )
                self.assertIn("Aktifkan Kembali", dup_old_finding.message)

    def test_active_raw_code_fallback_in_empty_db_load_preview_publish(self):
        factory = self._create_isolated_db()
        state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            h, v = _minimal_active_headers_and_row(include_optional=False)
            body = _make_xlsx([("Tunggal", [h, v])])
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                flow = validate_upload(
                    state, "tanpa_kamus.xlsx", body,
                    _active_meta("Aktif Tanpa Kamus"),
                    reference_path=False, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertTrue(flow["valid"])
                self.assertEqual(flow["candidate"].reference_mode, "raw_code_fallback")
                self.assertTrue(any(f.rule_code == "REFERENCE_DICTIONARY_UNAVAILABLE" for f in flow["findings"]))
                load_upload(state, warnings_acknowledged=True, connection_factory=factory)
                preview = preview_upload(state, connection_factory=factory)
                self.assertTrue(preview["can_publish"])
                pub = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub["is_current"])

    def test_historical_optional_null_dashboard_and_duplicates_and_one_change(self):
        factory = self._create_isolated_db()
        state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                # 1) Historical v1 without jml_pinjaman, non-SQLRESULT sheet, plus privacy column.
                body_h1 = _make_xlsx([("DataSelesai", [
                    ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "nama_nasabah"],
                    [date(2022, 1, 1), date(2022, 7, 1), date(2022, 6, 20), "Rahasia 1"],
                    [date(2022, 2, 1), date(2022, 8, 1), date(2022, 8, 20), "Rahasia 2"],
                ])])
                flow1 = validate_upload(
                    state, "historis_minimal_2022.xlsx", body_h1,
                    {"report_name": "Historis V1 Minimal", "scope_description": "Tanpa jml_pinjaman"},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertTrue(flow1["valid"])
                self.assertTrue(any(f.rule_code == "HISTORICAL_SHEET_FALLBACK" for f in flow1["findings"]))
                self.assertTrue(any(
                    f.rule_code == "OPTIONAL_COLUMN_MISSING" and f.field_name == "jml_pinjaman"
                    for f in flow1["findings"]
                ))
                load_upload(state, warnings_acknowledged=True, connection_factory=factory)
                preview1 = preview_upload(state, connection_factory=factory)
                self.assertTrue(preview1["can_publish"])
                pub1 = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub1["is_current"])

                # Executive Evaluasi Pembiayaan Selesai NULL-safety check (jml_pinjaman all NULL).
                summary = get_historical_summary(connection_factory=factory)
                self.assertEqual((summary["contracts"], summary["on_time"], summary["late"]), (2, 1, 1))
                self.assertEqual(summary["nominals"], [])
                from src.ui.executive.historical import analysis_html
                html = analysis_html(summary)
                self.assertIn("50,00%", html)

                # 2) Re-upload exact same historical content with different filename & stripped privacy col -> BLOCKING current!
                body_h1_dup = _make_xlsx([("LainLagi", [
                    ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans"],
                    [date(2022, 1, 1), date(2022, 7, 1), date(2022, 6, 20)],
                    [date(2022, 2, 1), date(2022, 8, 1), date(2022, 8, 20)],
                ])])
                flow_dup = validate_upload(
                    state, "salinan_historis.xlsx", body_h1_dup,
                    {"report_name": "Historis Duplikat Tayang", "scope_description": ""},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertFalse(flow_dup["valid"])
                self.assertTrue(any(f.rule_code == "DUPLICATE_CURRENT_PUBLICATION" for f in flow_dup["findings"]))

                # 3) Change 1 date by 1 day -> allowed, loaded, published!
                body_h2 = _make_xlsx([("DataSelesai", [
                    ["tgl_realisasi", "tgl_jatuh_tempo", "tgl_akhir_trans", "jml_pinjaman"],
                    [date(2022, 1, 1), date(2022, 7, 1), date(2022, 6, 21), Decimal("15000000")],
                    [date(2022, 2, 1), date(2022, 8, 1), date(2022, 8, 20), Decimal("25000000")],
                ])])
                flow2 = validate_upload(
                    state, "historis_revisi_1hari.xlsx", body_h2,
                    {"report_name": "Historis V2 Revisi", "scope_description": ""},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertTrue(flow2["valid"])
                load_upload(state, warnings_acknowledged=True, connection_factory=factory)
                preview_upload(state, connection_factory=factory)
                pub2 = publish_upload(state, confirmed=True, connection_factory=factory)
                self.assertTrue(pub2["is_current"])

                # 4) Re-upload v1 content -> BLOCKING previous (directs to Rollback)!
                flow_old = validate_upload(
                    state, "unggah_lama_v1.xlsx", body_h1,
                    {"report_name": "Historis Duplikat Lama", "scope_description": ""},
                    dataset_kind="historical", storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertFalse(flow_old["valid"])
                dup_old = next(
                    f for f in flow_old["findings"]
                    if f.rule_code == "DUPLICATE_HISTORICAL_PUBLICATION" and f.severity == "blocking"
                )
                self.assertIn("Aktifkan Kembali", dup_old.message)

    def test_missing_required_column_exposes_mapping_in_validate_upload_flow(self):
        factory = self._create_isolated_db()
        state = self._admin_session(factory)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            h, v = _minimal_active_headers_and_row(include_optional=False)
            h_bad = [c for c in h if c != "saldo_nominatif"]
            v_bad = [val for c, val in zip(h, v) if c != "saldo_nominatif"]
            body_bad = _make_xlsx([("SQLRESULT", [h_bad, v_bad])])
            with patch("src.auth.service.get_connection", factory), \
                 patch("src.auth.admin_actions.get_connection", factory):
                flow = validate_upload(
                    state, "kurang_kolom.xlsx", body_bad,
                    _active_meta("Kurang Kolom"),
                    reference_path=False, storage_root=root / "uploads",
                    connection_factory=factory,
                )
                self.assertFalse(flow["valid"])
                self.assertTrue(any(f.rule_code == "REQUIRED_COLUMN_MISSING" for f in flow["findings"]))
                self.assertIsNotNone(flow.get("column_mapping"))
                self.assertEqual(flow["column_mapping"]["missing_required"], ["saldo_nominatif"])


if __name__ == "__main__":
    unittest.main()
