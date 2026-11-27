import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch


class HistoricalCoverageTests(unittest.TestCase):
    def test_verified_aggregate_matches_each_published_scenario(self):
        from src.ui.executive.historical_coverage import load_coverage

        evidence = load_coverage()
        self.assertEqual((evidence.total, evidence.late, evidence.on_time), (742, 285, 457))
        self.assertEqual(list(evidence.scenarios), [5, 10, 20])
        for percent, expected in {
            5: (38, 25, "14.60", 260, 25, 25),
            10: (75, 48, "28.81", 237, 37, 55),
            20: (149, 91, "57.23", 194, 85, 94),
        }.items():
            with self.subTest(percent=percent):
                row = evidence.scenarios[percent]
                self.assertEqual(
                    (row.selected, row.late, f"{row.random_late:.2f}", row.outside,
                     row.tie_min, row.tie_max),
                    expected,
                )
                self.assertIsInstance(row.random_late, Decimal)

    def test_axis_and_width_follow_selected_capacity(self):
        from src.ui.executive.historical_coverage import _comparison_html, load_coverage

        evidence = load_coverage()
        for coverage, capacity in ((5, 38), (10, 75), (20, 149)):
            with self.subTest(coverage=coverage):
                html = _comparison_html(evidence, coverage)
                self.assertIn(f'<span>{capacity} kasus</span>', html)
                width = Decimal(evidence.scenarios[coverage].late) * 100 / capacity
                self.assertIn(f'style="width:{width}%"', html)

    def test_count_cards_render_final_integers_without_percentage_animation(self):
        from src.ui.executive.historical_coverage import _comparison_html, load_coverage

        evidence = load_coverage()
        for coverage, counts in ((5, (38, 25, 260)), (10, (75, 48, 237)), (20, (149, 91, 194))):
            with self.subTest(coverage=coverage):
                html = _comparison_html(evidence, coverage)
                cards = html.split('<figure', 1)[0]
                for count in counts:
                    self.assertIn(f'<strong>{count}</strong>', cards)
                self.assertNotIn('data-bmt-count', cards)
                self.assertIn('data-bmt-stage-bar', html)

    def test_missing_malformed_and_unverified_artifact_are_unavailable(self):
        from src.ui.executive.historical_coverage import COVERAGE_ARTIFACT, load_coverage

        path = Path("synthetic-results.json")
        with patch.object(Path, "read_bytes", side_effect=FileNotFoundError):
            self.assertIsNone(load_coverage(path))
        for payload in (b"invalid JSON", COVERAGE_ARTIFACT.read_bytes() + b"\n"):
            with patch.object(Path, "read_bytes", return_value=payload):
                self.assertIsNone(load_coverage(path))


if __name__ == "__main__":
    unittest.main()
