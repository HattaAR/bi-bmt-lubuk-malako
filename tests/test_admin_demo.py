"""Independent invariants for the fictional presentation data; no DB writes."""
from decimal import Decimal
import unittest
import os
from unittest.mock import patch
from scripts.demo_admin import active_rows,checked_database,expected,metadata


class DemoDataTests(unittest.TestCase):
    def test_database_target_rejects_production_and_ambiguous_names(self):
        for value in ('bi_bmt','mysql','bi_bmt_demo_admin_abc;DROP DATABASE x',
                      'bi_bmt_demo_admin_','bi_bmt_test_demo'):
            with self.subTest(value=value),self.assertRaises(ValueError):checked_database(value)
        self.assertEqual(checked_database('bi_bmt_demo_admin_0123456789ab'),'bi_bmt_demo_admin_0123456789ab')

    def test_independent_expected_totals_for_two_separate_positions(self):
        for updated,total,out,arrears,npf,menunggak,categories in (
            (False,8,63000000,4500000,15000000,5,{'L':4,'KL':2,'D':1,'M':1}),
            (True,10,81000000,1500000,6000000,3,{'L':7,'KL':1,'D':1,'M':1})):
            result=expected(active_rows(updated))
            self.assertEqual(result['contracts'],total)
            self.assertEqual(Decimal(result['outstanding_principal']),out)
            self.assertEqual(Decimal(result['overdue_principal']),arrears)
            self.assertEqual(Decimal(result['npf_outstanding']),npf)
            self.assertEqual(result['contracts_with_arrears'],menunggak)
            self.assertEqual(result['collectibility'],categories)
            self.assertAlmostEqual(Decimal(result['npf_percent']),Decimal(npf)/Decimal(out)*100)

    def test_identifiers_are_fictional_text_and_preserve_leading_zero(self):
        for updated in (False,True):
            rows=active_rows(updated)
            self.assertEqual(len({r['no_rekening'] for r in rows}),len(rows))
            for row in rows:
                self.assertRegex(row['no_rekening'],r'^000DEMO[0-9]{4}$')
                self.assertIn(row['kode_group1'],('DM01','DM02','DM03'))
                self.assertIn(row['kode_group2'],('DS01','DS02','DS03'))
        self.assertEqual([r['no_rekening'] for r in active_rows()],
                         [r['no_rekening'] for r in active_rows(True)][:8])

    def test_metadata_has_distinct_confirmed_positions_and_same_scope(self):
        first,second=metadata(1),metadata(2)
        self.assertEqual(first['scope_description'],second['scope_description'])
        self.assertEqual(first['position_date'].isoformat(),'2026-07-31')
        self.assertEqual(second['position_date'].isoformat(),'2026-08-31')
        self.assertFalse(first['position_unknown']);self.assertFalse(second['position_unknown'])
        self.assertNotEqual(first['position_date'],first['export_date'])

    def test_demo_badge_is_absent_from_normal_application(self):
        import app
        for enabled,database,shown in (('0','bi_bmt',False),('1','bi_bmt',False),
                                      ('1','bi_bmt_demo_admin_0123456789ab',True)):
            with patch.dict(os.environ,{'BI_BMT_DEMO_MODE':enabled,'DB_NAME':database}),\
                    patch('src.ui.executive.layout.load_styles'),\
                    patch.object(app,'entry_principal',return_value=None),patch.object(app,'st') as st:
                app.main()
                self.assertEqual(st.html.called,shown)


if __name__=='__main__':unittest.main()
