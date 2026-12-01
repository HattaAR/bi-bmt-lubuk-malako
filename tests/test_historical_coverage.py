import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from tests.svg_support import chart_svg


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

    def test_curve_and_active_coordinates_match_verified_evidence(self):
        from src.ui.executive.historical_coverage import _comparison_html, load_coverage

        evidence = load_coverage()
        for coverage, capacity in ((5, 38), (10, 75), (20, 149)):
            with self.subTest(coverage=coverage):
                html = _comparison_html(evidence, coverage)
                chart = chart_svg(html, "hi-capture-svg")
                curve = next(line for line in chart.findall('{*}polyline') if line.get('id')=='score')
                points = [tuple(map(Decimal, pair.split(','))) for pair in curve.get('points').split()]
                self.assertEqual(len(points),101)
                self.assertEqual((points[0],points[-1]),((Decimal(0),Decimal(100)),(Decimal(100),Decimal(0))))
                for (x, y), (inspected, captured) in zip(points, evidence.curve):
                    self.assertAlmostEqual(x, inspected * 100, places=4)
                    self.assertAlmostEqual(y, (1-captured) * 100, places=4)
                highlight=next(path for path in chart.findall('{*}path') if path.get('id')=='active')
                x = Decimal(capacity) / evidence.total * 100
                y = (1-Decimal(evidence.scenarios[coverage].late) / evidence.late) * 100
                self.assertEqual(highlight.get('d'),f'M0 {y:.5f}H{x:.5f}V100')
                self.assertIn('Acuan acak tanpa skor', html)
                self.assertIn('class="hi-capture-legend"', html)
                self.assertNotIn('hi-capture-series', html)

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
                self.assertNotIn('data-bmt-stage-bar', html)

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
