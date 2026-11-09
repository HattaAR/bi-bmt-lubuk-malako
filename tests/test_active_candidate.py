import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import xlrd

from src.etl.active_candidate import (
    CandidateValidationError,
    prepare_candidate,
)


def cell(value):
    kind = xlrd.XL_CELL_TEXT if isinstance(value, str) else xlrd.XL_CELL_NUMBER
    return xlrd.sheet.Cell(kind, value)


def active_row(account="0000123", **changes):
    row = {
        "no_rekening": account, "kode_group1": "001", "kode_group2": "02",
        "tgl_realisasi": "25-Jun-25", "tgl_jatuh_tempo": "25-Jun-26",
        "jml_pinjaman": "100.10", "saldo_nominatif": "80.05",
        "tunggakan_pokok": "10.00", "kolektibilitas": "L",
        "bi_jangka_waktu": 12, "bi_margin": "0.12", "sisa_margin": "5.00",
        "satuan_waktu_angsuran": "01", "akad": 1,
        "jenis_pinjaman": "01", "type_pinjaman": "02",
        "angsuranke": 1, "tunggakan_basil": 0,
    }
    row.update(changes)
    return {key: cell(value) for key, value in row.items()}


def reference_row(**changes):
    row = {
        "kode_group1": "001", "deskripsi_group1": "Petugas A",
        "kode_group2": "02", "deskripsi_group2": "Perdagangan",
    }
    row.update(changes)
    return {key: cell(value) for key, value in row.items()}


class CandidateFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.active = Path(self.tmp.name) / "active.xls"
        self.reference = Path(self.tmp.name) / "reference.xls"
        self.active.write_bytes(b"synthetic-active")
        self.reference.write_bytes(b"synthetic-reference")

    def prepare(self, rows=None, references=None, **kwargs):
        rows = rows if rows is not None else [(2, active_row())]
        references = references if references is not None else [(2, reference_row())]
        with patch("src.etl.active_candidate.read_xls", side_effect=[
            (SimpleNamespace(datemode=0), rows),
            (SimpleNamespace(datemode=0), references),
        ]):
            return prepare_candidate(self.active, self.reference, **kwargs)


class PrepareTests(CandidateFixture):
    def test_text_identifiers_and_decimal_totals_survive_enrichment(self):
        candidate = self.prepare([(2, active_row()), (3, active_row("0000456"))])
        self.assertEqual(candidate.rows[0].account_number, "0000123")
        self.assertEqual(candidate.rows[0].marketing_code, "001")
        self.assertEqual(candidate.rows[0].sector_code, "02")
        self.assertEqual(candidate.summary["rows"], 2)
        self.assertEqual(candidate.summary["unique_accounts"], 2)
        self.assertEqual(candidate.summary["totals"]["jml_pinjaman"], Decimal("200.20"))
        self.assertEqual(candidate.summary["unmapped_marketing"], 0)
        self.assertEqual(candidate.position_date, None)

    def test_invalid_maturity_preserves_raw_and_contract(self):
        candidate = self.prepare([(130, active_row(tgl_jatuh_tempo="25-Jun-85"))])
        row = candidate.rows[0]
        self.assertEqual(row.realization_date, date(2025, 6, 25))
        self.assertIsNone(row.maturity_date)
        self.assertIsNone(row.contract_duration_days)
        self.assertEqual(row.model_input_status, "ineligible")
        self.assertEqual(row.money["saldo_nominatif"], Decimal("80.05"))
        finding = next(f for f in candidate.findings if f.rule_code == "MATURITY_BEFORE_REALIZATION")
        self.assertEqual(finding.source_row_number, 130)
        self.assertIn("25-Jun-85", finding.message)
        self.assertEqual(finding.source, "active")

    def test_valid_dates_do_not_claim_model_eligibility(self):
        row = self.prepare().rows[0]
        self.assertEqual(row.contract_duration_days, 365)
        self.assertEqual(row.model_input_status, "not_checked")

    def test_duplicate_and_normalization_collision_are_blocking(self):
        for second in ("0000123", " 0000123 "):
            with self.subTest(second=second), self.assertRaises(CandidateValidationError):
                self.prepare([(2, active_row()), (3, active_row(second))])

    def test_numeric_account_or_group_is_never_guessed(self):
        with self.assertRaises(CandidateValidationError):
            self.prepare([(2, active_row(123))])
        candidate = self.prepare([(2, active_row(kode_group1=1))])
        self.assertIsNone(candidate.rows[0].marketing_code)
        self.assertEqual(candidate.summary["unmapped_marketing"], 1)

    def test_ambiguous_dictionary_is_blocking(self):
        with self.assertRaises(CandidateValidationError):
            self.prepare(references=[(2, reference_row()), (3, reference_row(deskripsi_group1="Petugas B"))])

    def test_repeated_dictionary_pairs_do_not_multiply_contracts(self):
        result = self.prepare(references=[(2, reference_row()), (3, reference_row())])
        self.assertEqual(len(result.rows), 1)
        self.assertEqual(result.marketing, {"001": "Petugas A"})

    def test_unknown_categories_and_codes_keep_contract(self):
        result = self.prepare([(2, active_row(kolektibilitas="X", kode_group1="099"))])
        self.assertEqual(result.summary["collectibility"], {"UNKNOWN": 1})
        self.assertEqual(result.rows[0].marketing_code, "099")
        self.assertEqual(result.summary["unmapped_marketing"], 1)

    def test_invalid_money_is_blocking_and_not_replaced_with_zero(self):
        for value in ("", "1,000", "-2", "1.001", "1000000000000000000.00"):
            with self.subTest(value=value), self.assertRaises(CandidateValidationError):
                self.prepare([(2, active_row(saldo_nominatif=value))])

    def test_same_inputs_have_same_key_and_changed_rules_or_sources_have_new_key(self):
        first = self.prepare()
        self.assertEqual(first.ingestion_key, self.prepare().ingestion_key)
        self.assertNotEqual(first.ingestion_key, self.prepare(mapping_version="active-v2").ingestion_key)
        self.assertNotEqual(first.ingestion_key, self.prepare(reference_sheet="OTHER").ingestion_key)
        self.reference.write_bytes(b"changed-reference")
        self.assertNotEqual(first.ingestion_key, self.prepare().ingestion_key)

    def test_changed_file_invalidates_prepared_candidate(self):
        candidate = self.prepare()
        self.active.write_bytes(b"changed")
        with self.assertRaises(CandidateValidationError):
            candidate.verify_sources()

    def test_optional_anomalies_are_null_without_losing_core_money(self):
        candidate = self.prepare([(2, active_row(bi_jangka_waktu=-12, sisa_margin="", bi_margin="bad"))])
        self.assertIsNone(candidate.rows[0].optional["recorded_tenor"])
        self.assertIsNone(candidate.rows[0].optional["remaining_margin"])
        self.assertEqual(candidate.rows[0].model_input_status, "ineligible")
        self.assertEqual(candidate.summary["totals"]["saldo_nominatif"], Decimal("80.05"))


if __name__ == "__main__":
    unittest.main()
