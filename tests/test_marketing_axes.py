"""Labels and geometry for the two 0–100% Marketing compositions."""

from decimal import Decimal
import unittest

from src.ui.executive.marketing import COUNT, OUTSTANDING, composition_html
from tests.test_marketing_redesign import Nodes, snapshot


class MarketingAxisTests(unittest.TestCase):
    def test_options_use_separate_units_on_the_same_percentage_scale(self):
        result = snapshot()
        for metric, label, share in (
            (COUNT, "Lancar: 1 kontrak", Decimal("50")),
            (OUTSTANDING, "Lancar: Rp90,00", Decimal("90")),
        ):
            with self.subTest(metric=metric):
                html = composition_html(result, metric)
                bars = [item for item in Nodes(html).nodes
                        if item.get("data-bmt-visual-key", "").startswith("1:")]
                self.assertEqual(sum(Decimal(item["data-bmt-geometry"]) for item in bars), 100)
                lancar = next(item for item in bars if item["data-bmt-visual-key"] == "1:L")
                self.assertEqual(Decimal(lancar["data-bmt-geometry"]), share)
                self.assertIn(label, lancar["title"])
                self.assertIn("<span>0%</span><span>100%</span>", html)

    def test_zero_outstanding_has_no_currency_geometry_and_keeps_count_chart(self):
        result = snapshot(zero=True)
        amount = composition_html(result, OUTSTANDING)
        self.assertIn("Sisa pokok nol", amount)
        self.assertIn("Rp0,00", amount)
        self.assertNotIn("data-bmt-stage-bar", amount)
        count = composition_html(result, COUNT)
        self.assertIn("Lancar: 1 kontrak. Porsi 50,00%.", count)
