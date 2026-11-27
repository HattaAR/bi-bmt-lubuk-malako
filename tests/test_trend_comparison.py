"""Comparison is tied to dated publications with explicit evidence."""
from datetime import date
from decimal import Decimal
import unittest
from unittest.mock import Mock, patch


def report(identifier, month, previous=None, source=None, **changes):
    return {
        "publication_id": identifier, "dataset_version_id": identifier + 100,
        "reference_dataset_version_id": 500, "previous_publication_id": previous,
        "status": "published", "position_date": date(2026, month, 1),
        "position_date_status": "confirmed", "scope_description": "Cakupan sintetis",
        "schema_version": "v1", "mapping_version": "v1", "validation_rule_version": "v1",
        "source_hashes": [source or f"{identifier:064x}"], "sources": [{"sheet": "SQLRESULT"}],
        **changes,
    }


def proof(early, late, **changes):
    from src.database.trend_comparison import publication_signature, TEST_KPI_DEFINITION

    return {
        "early_signature": publication_signature(early),
        "late_signature": publication_signature(late),
        "scope_evidence": "Cakupan sintetis diperiksa",
        "definition_evidence": "Pemetaan dan definisi diperiksa",
        "kpi_definition": TEST_KPI_DEFINITION,
        **changes,
    }


class TrendComparisonTests(unittest.TestCase):
    def test_manifest_is_ignored_outside_actual_synthetic_database(self):
        from src.database.trend_comparison import test_evidence

        cursor = Mock()
        cursor.fetchone.return_value = {"database_name": "bi_bmt"}
        with patch.dict("os.environ", {"BI_BMT_TREND_TEST_APPROVALS": "proof.json"}):
            with patch("src.database.trend_comparison.Path.open") as opened:
                self.assertEqual(test_evidence(cursor), [])
                opened.assert_not_called()

    def test_correction_from_current_chain_supersedes_old_approval(self):
        from src.database.trend_comparison import approved_pairs

        original = report(1, 1)
        february = report(2, 2, 1)
        correction = report(3, 1, 2)
        reports = [correction, original, february]
        self.assertEqual(approved_pairs(reports, correction, [proof(original, february)]), {})
        pairs = approved_pairs(reports, correction, [proof(correction, february)])
        self.assertEqual(list(pairs), [(3, 2)])  # chronological positions, not publication order

    def test_dates_sources_versions_and_evidence_all_have_to_match(self):
        from src.database.trend_comparison import approved_pairs

        january = report(1, 1)
        february = report(2, 2, 1)
        bad_cases = [
            (february, []),
            (february, [proof(january, february, scope_evidence="")]),
            (february, [proof(january, february, definition_evidence="")]),
            (february, [proof(january, february, kpi_definition="other")]),
        ]
        for overrides in (
            {"position_date_status": "unknown"},
            {"position_date": january["position_date"]},
            {"source_hashes": january["source_hashes"]},
            {"source_hashes": []},
            {"previous_publication_id": None},
            {"mapping_version": "changed"},
        ):
            bad = dict(february, **overrides)
            bad_cases.append((bad, [proof(january, bad)]))
        for second, evidence in bad_cases:
            with self.subTest(second=second, evidence=evidence):
                self.assertEqual(approved_pairs([january, second], second, evidence), {})
        tampered = dict(february, scope_description="Cakupan berbeda")
        self.assertEqual(approved_pairs([january, tampered], tampered, [proof(january, february)]), {})

    def test_each_period_value_and_npf_change_are_from_published_snapshots(self):
        from src.database.trend_comparison import compare_snapshots

        def snapshot(count, balance, arrears, npf, category):
            return {
                "kpis": {"active_contracts": count, "outstanding_principal": Decimal(balance),
                         "overdue_principal": Decimal(arrears), "npf_percent": npf},
                "composition": [{"code": "KL", "contracts": 1,
                                 "outstanding_principal": Decimal(category)}],
            }
        start = snapshot(2, 1000, 60, Decimal(20), 200)
        end = snapshot(3, 2000, 100, Decimal(25), 500)
        result = compare_snapshots(start, end)
        self.assertEqual(result["metrics"]["active_contracts"], (2, 3, 1))
        self.assertEqual(result["metrics"]["outstanding_principal"], (1000, 2000, 1000))
        self.assertEqual(result["metrics"]["overdue_principal"], (60, 100, 40))
        self.assertEqual(result["metrics"]["npf_percent"], (20, 25, 5))
        self.assertEqual(result["composition"]["KL"]["outstanding_principal"], (200, 500, 300))
        end["kpis"]["npf_percent"] = None
        self.assertNotIn("npf_percent", compare_snapshots(start, end)["metrics"])

    def test_history_keeps_technical_identifiers_in_metadata(self):
        from src.ui.executive.history_trends import detail_html, reports_html

        row = report(1, 7, report_name="a" * 64, contracts=4, export_period_text="Juli 2026",
                     position_date=None, position_date_status="unknown")
        row["sources"] = [{"sheet": "SQLRESULT", "filename": "sintetis.xls", "uploaded_at": None}]
        html = reports_html([row], row)
        self.assertIn("Pembiayaan aktif", html)
        self.assertIn("Juli 2026", html)
        self.assertIn("Belum dikonfirmasi", html)
        self.assertNotIn("31-07-2026", html)
        self.assertNotIn(row["source_hashes"][0], html)
        detail = detail_html(row, row)
        self.assertIn(row["source_hashes"][0], detail)
        self.assertIn("ID versi dataset", detail)
