"""Step-chart presentation must consume, never recompute, service schedules."""
from copy import deepcopy
from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
import unittest
from src.services.simulation import simulate_principal


class Nodes(HTMLParser):
    def __init__(self,html):super().__init__();self.nodes=[];self.feed(html)
    def handle_starttag(self,tag,attrs):self.nodes.append(dict(attrs))


class SimulationChartTests(unittest.TestCase):
    def test_initial_and_each_event_copy_exact_service_values(self):
        from src.ui.executive.simulation import step_points,step_chart_html
        result=simulate_principal(Decimal('100.00'),3,date(2024,1,31));before=deepcopy(result)
        points=step_points(result)
        self.assertEqual(len(points),4)
        self.assertEqual(points[0]['balance'],result['principal'])
        self.assertEqual(points[0]['date'],result['start_date'])
        self.assertTrue(points[0]['before_payment'])
        for point,row in zip(points[1:],result['schedule']):
            for key in ('period','date','principal','balance'):self.assertEqual(point[key],row[key])
        self.assertEqual(result,before)
        html=step_chart_html(result)
        path=next(n for n in Nodes(html).nodes if n.get('class')=='sm-step-line')['d']
        self.assertEqual(path.count('H'),3);self.assertEqual(path.count('V'),3)
        self.assertNotIn('L',path)
        self.assertIn('29-02-2024',html);self.assertIn('sebelum pembayaran pertama',html)

    def test_all_chart_points_and_table_preserve_rounding_zero_and_tiny_amounts(self):
        from src.ui.executive.simulation import step_points,step_chart_html,schedule_html
        for principal,months in ((Decimal('0'),12),(Decimal('.02'),4),(Decimal('1000000.01'),3)):
            result=simulate_principal(principal,months,date(2024,2,29));points=step_points(result)
            self.assertEqual(points[-1]['balance'],Decimal(0))
            self.assertEqual(sum(p['principal'] for p in points[1:]),principal)
            self.assertTrue(all(p['balance']>=0 for p in points))
            html=step_chart_html(result)
            nodes=[n for n in Nodes(html).nodes if 'sm-step-point' in n.get('class','').split()]
            self.assertEqual([Decimal(n['data-balance']) for n in nodes],[p['balance'] for p in points])
            self.assertIn('Rp0,00',schedule_html(result))

    def test_no_chart_before_calculation_or_for_invalid_schedule(self):
        from src.ui.executive.simulation import step_chart_html
        self.assertEqual(step_chart_html(None),'')
        result=simulate_principal(Decimal('100'),3,date(2024,1,31))
        for mutate in (lambda r:r['schedule'].pop(),lambda r:r['schedule'][-1].update(balance=Decimal('1')),
                       lambda r:r['schedule'][0].update(balance=Decimal('-1'))):
            bad=deepcopy(result);mutate(bad)
            self.assertEqual(step_chart_html(bad),'')
