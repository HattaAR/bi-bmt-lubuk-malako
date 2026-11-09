"""Recorded JSON money presentation: no new reconciliation or zero fallback."""
from decimal import Decimal
import unittest


class RecordedMoneyTests(unittest.TestCase):
    def test_stored_strings_and_missing_values_remain_distinct(self):
        from src.ui.admin.history import stored_money
        self.assertEqual(stored_money('960.00'),'Rp960,00')
        self.assertEqual(stored_money(Decimal('0.00')),'Rp0,00')
        for value in (None,'','unreadable','NaN','Infinity'):
            with self.subTest(value=value):self.assertIsNone(stored_money(value))
