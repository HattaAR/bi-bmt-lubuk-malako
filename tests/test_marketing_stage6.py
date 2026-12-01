"""Decision examples and reconciliation for the two Marketing tabs."""

from decimal import Decimal
import os
import re
import unittest

from tests.marketing_stage6_support import install_fixture, rows, synthetic_database
from tests.svg_support import chart_svg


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

    def test_workload_mirrors_independent_scales_and_breaks_ties(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.layout import kpi_rupiah_html
        from src.ui.executive.marketing import workload_html
        from src.ui.executive.marketing_workload import ordered_workload_groups

        self.assertEqual(kpi_rupiah_html(Decimal("6497629974.00")), 'Rp6.497.629.974<span class="bmt-kpi-dec">,00</span>')
        self.assertEqual(kpi_rupiah_html(None), "—")

        rows = [
            dict(active_fact_id=i, marketing_id=marketing, marketing_name=name,
                 mapping_status='mapped', collectibility_code=code,
                 outstanding_principal='2000', overdue_principal=arrears)
            for i, (marketing, name, code, arrears) in enumerate(
                [(1, 'A', 'KL', '10'), (1, 'A', 'L', '10'), (1, 'A', 'L', '0'),
                 (2, 'B', 'D', '600'), (3, 'C', 'L', None), (4, 'D', 'L', '0'),
                 (5, 'Z', 'L', '600'), (6, '<Nama & aman>', 'KL', '100')], 1)
        ]
        result_data = dict(summarize(rows), publication={'publication_id': 1})
        html = workload_html(result_data)
        self.assertIn('2 dari 3 kontrak perlu ditinjau (66,67%)', html)
        self.assertIn('Rp20,00', html)
        self.assertIn('Rp600,00', html)
        result_rows = dict(re.findall(r'<tr data-marketing="([^"]+)">(.*?)</tr>', html))
        self.assertEqual(list(result_rows), ['1', '2', '5', '6', '4', '3'])
        self.assertEqual([g['key'] for g in ordered_workload_groups(result_data)], ['1', '2', '5', '6', '4', '3'])
        header = re.search(r'<thead>(.*?)</thead>', html).group(1)
        self.assertEqual(re.findall(r'<th [^>]*>(?:<span [^>]*>)?([^<]+)', header),
                         ['Kontrak perlu ditinjau', 'Marketing', 'Tunggakan pokok'])
        first = result_rows['1']
        self.assertLess(first.index('class="mk-workload-cases"'), first.index('<th scope="row">A</th>'))
        self.assertLess(first.index('<th scope="row">A</th>'), first.index('class="mk-workload-arrears"'))
        self.assertIn('mk-workload-scale-max">2</span>', html)
        self.assertIn('mk-workload-scale-max">Rp600,00</span>', html)
        self.assertIn('mk-workload-scale-zero">0</span>', html)
        self.assertIn('mk-workload-scale-zero">Rp0</span>', html)
        self.assertNotIn('mk-workload-track', html)
        for key, expected in {
            '1': ['100.00000', '3.33333'], '2': ['50.00000', '100.00000'],
            '5': ['50.00000', '100.00000'], '6': ['50.00000', '16.66667'],
            '4': ['0.00000', '0.00000'], '3': [],
        }.items():
            self.assertEqual(re.findall(r'width:([\d.]+)%', result_rows[key]), expected)
        self.assertIn('mk-workload-value mk-workload-max">2</span>', result_rows['1'])
        self.assertIn('mk-workload-value mk-workload-max">Rp600,00</span>', result_rows['2'])
        self.assertIn('mk-workload-value mk-workload-max">Rp600,00</span>', result_rows['5'])
        self.assertIn('mk-workload-value">0</span>', result_rows['4'])
        self.assertIn('mk-workload-value">Rp0</span>', result_rows['4'])
        self.assertIn('&lt;Nama &amp; aman&gt;', result_rows['6'])
        self.assertIn('Kasus terbanyak pada A (2 kasus)',html)
        self.assertIn('Tunggakan terbesar pada B (Rp600,00)',html)
        self.assertIn('belum dapat dipastikan', result_rows['3'])
        self.assertNotIn('Garis putus-putus', html)

        thousands = workload_html(dict(summarize([
            dict(active_fact_id=1, marketing_id=1, marketing_name='A', mapping_status='mapped',
                 collectibility_code='KL', outstanding_principal='5000000', overdue_principal='750000'),
        ]), publication={'publication_id': 1}))
        self.assertIn('Tunggakan terbesar pada A (Rp750 ribu)', thousands)
        self.assertIn('mk-workload-value mk-workload-max">Rp750 ribu</span>', thousands)
        self.assertIn('mk-workload-scale-max">Rp750 ribu</span>', thousands)

    def test_empty_and_single_zero_group(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import workload_html

        zero = dict(active_fact_id=1,marketing_id=1,marketing_name='A',mapping_status='mapped',
                    collectibility_code='L',outstanding_principal='0',overdue_principal='0')
        html = workload_html(summarize([zero]))
        self.assertIn('Tidak ada kasus perlu ditinjau · Tidak ada tunggakan pokok',html)
        self.assertEqual(html.count('style="width:0.00000%"'), 2)
        self.assertNotIn('mk-workload-max', html)
        self.assertNotIn('mk-workload-scale-max', html)
        self.assertNotIn('mk-workload-ranking',workload_html(summarize([])))

        only_cases = workload_html(summarize([dict(zero, collectibility_code='KL')]))
        self.assertIn('style="width:100.00000%"', only_cases)
        self.assertIn('style="width:0.00000%"', only_cases)
        self.assertEqual(only_cases.count('mk-workload-max'), 1)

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
