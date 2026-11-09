"""Presentation contracts; actual KPI formulas remain in the existing service."""
from decimal import Decimal
import unittest
from unittest.mock import patch


class HomeRedesignTests(unittest.TestCase):
    def test_metric_unit_counter_and_context_are_consistent(self):
        from src.ui.executive.home import composition_chart
        result={'publication':{},'filters':{'marketing_id':1},'composition':[],
                'kpis':{'active_contracts':1,'outstanding_principal':Decimal('900000000')}}
        from html.parser import HTMLParser
        class Scope(HTMLParser):
            def handle_starttag(self,tag,attrs):
                values=dict(attrs)
                if 'data-bmt-context' in values:self.scope=values
        with patch('src.ui.executive.home.st.html') as render:
            composition_chart(result,'Jumlah Kontrak');contracts=render.call_args.args[0]
            composition_chart(result,'Outstanding');amount=render.call_args.args[0]
        self.assertIn('data-bmt-final="1 kontrak"',contracts)
        self.assertIn('data-bmt-final="Rp900,00 juta"',amount)
        a,b=Scope(),Scope();a.feed(contracts);b.feed(amount)
        self.assertEqual(a.scope['data-bmt-context'],b.scope['data-bmt-context'])
        self.assertNotEqual(a.scope['data-bmt-snapshot'],b.scope['data-bmt-snapshot'])

    def test_counter_exact_final_and_decimal_currency(self):
        from src.ui.executive.home import number_markup
        html=number_markup(Decimal('6497629974.00'),'Rp6,50 miliar',scale=Decimal('1000000000'),prefix='Rp',suffix=' miliar')
        self.assertIn('data-bmt-count="6.497629974',html)
        self.assertIn('data-bmt-final="Rp6,50 miliar"',html)
        self.assertIn('data-bmt-prefix="Rp"',html)
        self.assertIn('data-bmt-suffix=" miliar"',html)
        self.assertIn('bmt-motion-sr',html)
        self.assertNotIn('aria-live',html)
        self.assertEqual(number_markup(None,'—'),'—')

    def test_category_plot_keeps_service_shares_and_unknown(self):
        from src.ui.executive.home import composition_chart, category_panel
        rows=[{'code':'L','contracts':3,'outstanding_principal':Decimal('60'), 'contract_share_percent':Decimal('75'),'outstanding_share_percent':Decimal('60')},
              {'code':'UNKNOWN','contracts':1,'outstanding_principal':Decimal('40'), 'contract_share_percent':Decimal('25'),'outstanding_share_percent':Decimal('40')}]
        result={'publication':{},'filters':{},'composition':rows,'kpis':{'active_contracts':4,'outstanding_principal':Decimal('100')}}
        with patch('src.ui.executive.home.st.html') as render:
            composition_chart(result,'Outstanding')
            html=render.call_args.args[0]
            self.assertIn('height:60%',html)
            self.assertIn('height:40%',html)
            self.assertIn('Tidak dikenali',html)
            self.assertNotIn('data-bmt-home-bar="0"',html)
            category_panel(result)
            self.assertIn('width:40%',render.call_args.args[0])
            composition_chart(result,'Jumlah Kontrak')
            self.assertIn('height:75%',render.call_args.args[0])
            self.assertIn('height:25%',render.call_args.args[0])

    def test_unavailable_share_has_no_fake_bar(self):
        from src.ui.executive.home import composition_chart
        result={'publication':{},'filters':{},'composition':[{'code':'KL','contracts':1,'outstanding_principal':Decimal('0'),'contract_share_percent':Decimal('100'),'outstanding_share_percent':None}],
                'kpis':{'active_contracts':1,'outstanding_principal':Decimal('0')}}
        with patch('src.ui.executive.home.st.html') as render:
            composition_chart(result,'Outstanding')
        html=render.call_args.args[0]
        self.assertNotIn('data-bmt-home-bar',html)
        self.assertIn('Persentase outstanding tidak tersedia',html)


if __name__=='__main__':unittest.main()
