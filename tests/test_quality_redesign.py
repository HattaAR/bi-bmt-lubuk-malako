"""Presentation/data contracts for the donut and proportional arrears chart."""
from decimal import Decimal
from html.parser import HTMLParser
import unittest
from unittest.mock import patch


class Circles(HTMLParser):
    def __init__(self):super().__init__();self.slices=[]
    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if data.get('class')=='qp-slice-source':self.slices.append(data)


class QualityRedesignTests(unittest.TestCase):
    def test_selected_metric_cannot_become_an_unlabelled_fallback(self):
        from src.ui.executive.portfolio_quality import _retain_metric
        state={'quality_composition_basis':'Jumlah Kontrak'}
        with patch('src.ui.executive.portfolio_quality.st.session_state',state):
            _retain_metric()
            state['quality_composition_basis']=None
            _retain_metric()
            self.assertEqual(state['quality_composition_basis'],'Jumlah Kontrak')
            state['quality_composition_basis']='Outstanding'
            _retain_metric()
            self.assertEqual(state['quality_composition_last'],'Outstanding')
    def snapshot(self,groups):
        from src.database.active_kpis import _summarize
        return _summarize({'position_date':None}, {},[dict(category=code,contracts=count,original_principal=Decimal(value),outstanding_principal=Decimal(value),overdue_principal=Decimal(overdue),contracts_with_arrears=int(Decimal(overdue)>0)) for code,count,value,overdue in groups])

    def test_donut_reconciles_both_metrics_and_has_no_zero_slice(self):
        from src.ui.executive.portfolio_quality import quality_html
        result=self.snapshot([('L',97,'970','4'),('KL',2,'20','7'),('M',1,'10','2')])
        for metric,total in [('Outstanding',Decimal('1000')),('Jumlah Kontrak',Decimal('100'))]:
            html=quality_html(result,metric);p=Circles();p.feed(html)
            self.assertEqual(sum(Decimal(s['data-value']) for s in p.slices),total)
            self.assertEqual({s['data-category'] for s in p.slices},{'L','KL','M'})
            self.assertEqual(sum(Decimal(s['data-share']) for s in p.slices),Decimal(100))
            self.assertNotIn('Acuan analisis',html)

    def test_zero_and_unknown_stay_explicit(self):
        from src.ui.executive.portfolio_quality import quality_html
        result=self.snapshot([('UNKNOWN',1,'0','0')])
        html=quality_html(result,'Outstanding');p=Circles();p.feed(html)
        self.assertFalse(p.slices);self.assertIn('Tidak dikenali',html)
        self.assertIn('Komposisi belum tersedia',html)
        self.assertNotIn('data-bmt-quality-donut',html)
        html=quality_html(result,'Jumlah Kontrak');p=Circles();p.feed(html)
        self.assertEqual(len(p.slices),1);self.assertEqual(p.slices[0]['data-share'],'100')

    def test_arrears_normalization_starts_at_zero_and_table_keeps_full_values(self):
        from src.ui.executive.portfolio_quality import quality_html
        html=quality_html(self.snapshot([('L',1,'980','10'),('KL',1,'20','5')]))
        self.assertIn('data-arrears="10"',html);self.assertIn('data-arrears="5"',html)
        self.assertIn('width:100%',html);self.assertIn('width:50.0%',html)
        self.assertIn('Rp980,00',html);self.assertIn('Rp20,00',html)
        self.assertIn('Porsi kontrak',html);self.assertIn('Porsi outstanding',html)


if __name__=='__main__':unittest.main()
