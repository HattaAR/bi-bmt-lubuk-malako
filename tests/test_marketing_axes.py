"""Quality ring geometry and contract shares in the unified card."""

from decimal import Decimal
import unittest

from src.ui.executive.marketing import quality_card_html
from tests.test_marketing_redesign import snapshot
from tests.svg_support import chart_svg


class MarketingAxisTests(unittest.TestCase):
    def test_one_card_shows_balance_ring_and_contract_share(self):
        html = quality_card_html(snapshot()["groups"][0])
        ring = chart_svg(html, "mk-ring-svg")
        shares = {arc.get("data-category"): Decimal(arc.get("data-share"))
                  for arc in ring.findall("{*}circle") if arc.get("data-category")}
        self.assertEqual(shares, {"L": Decimal(90), "KLD": Decimal(10)})
        self.assertIn("<strong>10,00%</strong><span>NPF (KL/D/M)</span>", html)
        self.assertIn("<dt>Kontrak KL/D/M</dt><dd>1 kontrak (50,00%)</dd>", html)

    def test_zero_outstanding_has_neutral_ring_and_keeps_contract_share(self):
        amount = quality_card_html(snapshot(zero=True)["groups"][0])
        self.assertIn("Sisa pokok nol", amount)
        self.assertIn("Rp0,00", amount)
        self.assertIn("T/A", amount)
        self.assertTrue(all(arc.get("data-category") is None for arc in
                            chart_svg(amount,"mk-ring-svg").findall("{*}circle")))
        self.assertIn("<dt>Kontrak KL/D/M</dt><dd>1 kontrak (50,00%)</dd>", amount)
