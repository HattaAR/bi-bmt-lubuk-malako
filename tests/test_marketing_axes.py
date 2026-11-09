"""Display-axis units only; no database connection needed."""
from decimal import Decimal
import unittest
from src.ui.executive.marketing import axis_labels,chart_scale


class MarketingAxisTests(unittest.TestCase):
    def test_shared_currency_unit_for_short_labels(self):
        low,high,ticks=chart_scale([Decimal('1000000'),Decimal('700000')])
        unit,labels=axis_labels(ticks,'arrears')
        self.assertEqual(unit,'Rp juta')
        self.assertEqual(labels,['0,0','0,2','0,4','0,6','0,8','1,0','1,2'])
        self.assertTrue(all(len(label)<=4 for label in labels))

    def test_zero_negative_and_small_currency_domains(self):
        for values in ([Decimal(0)],[Decimal('-3'),Decimal('1')],[Decimal('.01')]):
            low,high,ticks=chart_scale(values)
            self.assertLess(low,high)
            self.assertLessEqual(low,min(values));self.assertGreaterEqual(high,max(values))
            unit,labels=axis_labels(ticks,'arrears')
            self.assertEqual(len(set(labels)),len(ticks))
            self.assertEqual(unit,'Rp')

    def test_ratio_axis_keeps_percentage_unit(self):
        low,high,ticks=chart_scale([Decimal('9.51')])
        unit,labels=axis_labels(ticks,'npf')
        self.assertEqual(unit,'')
        self.assertEqual(labels[-1],'12,00%')
