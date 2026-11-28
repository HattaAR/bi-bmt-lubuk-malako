"""Decision examples and reconciliation for the two Marketing tabs."""

from decimal import Decimal
import os
import unittest

from tests.marketing_stage6_support import install_fixture, rows, synthetic_database
from tests.svg_support import chart_svg
from tests.test_marketing_redesign import Nodes


class MarketingDecisionTests(unittest.TestCase):
    def test_quality_orders_by_outstanding_then_contracts_and_renders_all_rings(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import ordered_groups, quality_card_html

        facts = [
            dict(active_fact_id=i, marketing_id=identifier, marketing_name=name,
                 mapping_status='mapped', collectibility_code='L',
                 outstanding_principal=amount, overdue_principal='0')
            for i, (identifier, name, amount) in enumerate(
                [(1, 'A', '300'), (2, 'Z', '100'), (2, 'Z', '100'), (3, 'C', None),
                 (4, 'B', '200')], 1)
        ]
        result = dict(summarize(facts), publication={'publication_id':1})
        groups = ordered_groups(result)
        self.assertEqual(tuple(group["id"] for group in groups), (1, 2, 4, 3))
        for group in groups:
            html = quality_card_html(group)
            self.assertIsNotNone(chart_svg(html, "mk-ring-svg").find("{*}circle"))
            self.assertIn('<span>NPF (KL/D/M)</span>', html)
        self.assertIn('sisa pokok tidak valid atau kosong', html)

    def test_workload_coordinates_and_radius_use_separate_measures(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import workload_html

        rows = [
            dict(active_fact_id=i, marketing_id=marketing, marketing_name=name,
                 mapping_status='mapped', collectibility_code=code,
                 outstanding_principal='2000', overdue_principal=arrears)
            for i, (marketing, name, code, arrears) in enumerate(
                [(1, 'A', 'KL', '10'), (1, 'A', 'L', '10'), (1, 'A', 'L', '0'),
                 (2, 'B', 'D', '600'), (3, 'C', 'L', None)], 1)
        ]
        html = workload_html(dict(summarize(rows), publication={'publication_id': 1}))
        self.assertIn('2 dari 3 kontrak perlu ditinjau (66,67%)', html)
        self.assertIn('Rp20,00', html)
        self.assertIn('Rp600,00', html)
        bubbles={n['data-marketing']: n for n in Nodes(html).nodes if n.get('class')=='mk-bubble'}
        self.assertEqual(set(bubbles),{'1','2'})
        self.assertIn('left:100.00000%;top:96.66667%;--diameter:34.000px',bubbles['1']['style'])
        self.assertIn('left:50.00000%;top:0.00000%;--diameter:19.630px',bubbles['2']['style'])
        self.assertIsNotNone(chart_svg(html,"mk-bubble-svg").find('{*}circle'))
        plot=chart_svg(html,'mk-quadrant-svg')
        mean=next(path for path in plot.findall('{*}path') if path.get('id')=='average')
        self.assertEqual(mean.get('d'),'M75.00000 0V100 M0 48.33333H100')
        self.assertIn('Kasus terbanyak pada A (2 kasus)',html)
        self.assertIn('Tunggakan terbesar pada B (Rp600,00)',html)
        self.assertIn('belum dapat dipastikan', html)

    def test_empty_and_single_zero_group(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import workload_html

        zero = dict(active_fact_id=1,marketing_id=1,marketing_name='A',mapping_status='mapped',
                    collectibility_code='L',outstanding_principal='0',overdue_principal='0')
        html = workload_html(summarize([zero]))
        self.assertIn('Tidak ada kasus perlu ditinjau · Tidak ada tunggakan pokok',html)
        self.assertIn('left:0.00000%;top:100.00000%;--diameter:8.000px',html)
        self.assertNotIn('mk-quadrant-svg',workload_html(summarize([])))

    def test_count_rate_and_composition_have_separate_denominators(self):
        from src.services.marketing_groups import summarize

        data = [
            dict(active_fact_id=index, marketing_id=marketing + 1,
                 marketing_name=("Marketing A", "Marketing B")[marketing], mapping_status="mapped",
                 outstanding_principal=outstanding, overdue_principal=arrears, collectibility_code=code)
            for index, (code, _, outstanding, arrears, marketing, _) in enumerate(rows()[:50], 1)
        ]
        a, b = summarize(data)["groups"]
        self.assertEqual((a["review_contracts"], a["contracts"], a["review_share_percent"]), (8, 40, Decimal(20)))
        self.assertEqual((b["review_contracts"], b["contracts"], b["review_share_percent"]), (4, 10, Decimal(40)))
        self.assertEqual(a["collectibility"]["KL"], {
            "contracts": 3, "contract_share_percent": Decimal("7.5"),
            "outstanding_principal": Decimal(27000000),
            "outstanding_share_percent": Decimal(27000000) / Decimal(75500000) * 100,
        })
        self.assertEqual(a["outstanding_principal"], Decimal(75500000))
        self.assertEqual(a["overdue_principal"], Decimal(750000))

    def test_invalid_and_zero_read_differently_and_unknown_remains_in_scope(self):
        from src.services.marketing_groups import summarize

        data = [dict(active_fact_id=1, marketing_id=1, marketing_name="",
                     collectibility_code="OTHER", outstanding_principal="0", overdue_principal=None)]
        group = summarize(data)["groups"][0]
        self.assertEqual(group["label"], "Marketing tidak diketahui")
        self.assertEqual(group["collectibility"]["UNKNOWN"]["outstanding_principal"], Decimal(0))
        self.assertIsNone(group["collectibility"]["UNKNOWN"]["outstanding_share_percent"])
        self.assertIsNone(group["review_share_percent"])
        data[0]["overdue_principal"] = "0"
        self.assertEqual(summarize(data)["groups"][0]["review_share_percent"], Decimal(0))
        self.assertIsNone(summarize([])["totals"]["review_share_percent"])


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated synthetic DB required")
class MarketingReconciliationTests(unittest.TestCase):
    def test_ringkasan_and_monitoring_reconcile_with_same_snapshot_before_pagination(self):
        from src.database.active_kpis import get_active_kpis
        from src.database.marketing_analysis import get_marketing_analysis
        from src.database.monitoring import get_monitoring

        with synthetic_database() as (holder, _):
            stored = install_fixture(holder)
            for sector, expected in ((None, (52, 13, 110500000, 1250000)),
                                     (stored["sectors"][0], (42, 7, 73000000, 600000))):
                kw = dict(sector_id=sector, connection_factory=holder.factory)
                marketing = get_marketing_analysis(**kw)
                summary = get_active_kpis(include_context=True, **kw)
                self.assertEqual(marketing["publication"]["publication_id"], stored["publication"])
                self.assertEqual(summary["publication"]["publication_id"], stored["publication"])
                total = marketing["totals"]
                self.assertEqual(tuple(total[key] for key in (
                    "contracts", "review_contracts", "outstanding_principal", "overdue_principal")), expected)
                self.assertEqual(summary["kpis"]["active_contracts"], total["contracts"])
                self.assertEqual(summary["kpis"]["outstanding_principal"], total["outstanding_principal"])
                self.assertEqual(summary["kpis"]["overdue_principal"], total["overdue_principal"])
                self.assertEqual(summary["context"]["review"]["total"], total["review_contracts"])
                for category in summary["composition"]:
                    actual = total["collectibility"][category["code"]]
                    self.assertEqual(actual["contracts"], category["contracts"])
                    self.assertEqual(actual["outstanding_principal"], category["outstanding_principal"])
                for group in marketing["groups"]:
                    filters = dict(kw, marketing_id=group["id"], scope="review", page_size=5,
                                   expected_publication_id=stored["publication"])
                    linked = get_monitoring(**filters)
                    self.assertEqual(linked["summary"]["contracts"], group["review_contracts"])
                    codes = [row["financing_code"]
                             for page in range(1, linked["pages"] + 1)
                             for row in get_monitoring(**filters, page=page)["rows"]]
                    self.assertEqual(len(codes), len(set(codes)))
                    self.assertEqual(len(codes), group["review_contracts"])
            holder.portfolio([("L", "10", "0", "0", 0, 0)])
            stale = get_monitoring(connection_factory=holder.factory,
                                   expected_publication_id=stored["publication"])
            self.assertEqual(stale["status"], "stale_scope")
            self.assertFalse(stale["rows"])
