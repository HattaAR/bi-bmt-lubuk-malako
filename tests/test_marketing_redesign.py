"""Presentation contracts; all KPI formulas stay in existing services."""
from decimal import Decimal
from html.parser import HTMLParser
import unittest


def snapshot(zero=False,unknown=False):
    from src.services.marketing_groups import summarize
    rows=[]
    for i,items in enumerate([[('L','90'),('KL','10')],[('M','20')]]):
        for code,value in items:
            rows.append(dict(active_fact_id=len(rows)+1,marketing_id=i+1,marketing_name='<Nama panjang & aman>' if i==0 else 'UNKNOWN',
                mapping_status='mapped' if i==0 else 'unmapped',collectibility_code='UNKNOWN' if unknown and i==1 else code,
                outstanding_principal=Decimal('0') if zero else Decimal(value),overdue_principal=Decimal('1')))
    return dict(publication={'publication_id':7},filters={},**summarize(rows))


class Nodes(HTMLParser):
    def __init__(self,html):super().__init__();self.nodes=[];self.feed(html)
    def handle_starttag(self,tag,attrs):self.nodes.append(dict(attrs))


class MarketingRedesignTests(unittest.TestCase):
    def test_card_keeps_category_details_and_exact_currency(self):
        from src.ui.executive.marketing import quality_card_html
        html=quality_card_html(snapshot()['groups'][0])
        self.assertIn('Lancar: 1 kontrak (50,00%) · Rp90,00 (90,00% sisa pokok).',html)
        self.assertIn('<dd title="Rp100,00">Rp100,00</dd>',html)
        self.assertIn('<strong>10,00%</strong><span>NPF (KL/D/M)</span>',html)
        self.assertNotIn('<Nama panjang',html);self.assertIn('&lt;Nama panjang',html)

    def test_quality_guide_uses_filter_context_and_identifies_both_denominators(self):
        from src.ui.executive.marketing import quality_summary_html
        result=snapshot()
        html=quality_summary_html(result)
        self.assertIn('NPF berbasis sisa pokok',html)
        self.assertIn('porsi kontrak KL/D/M',html)
        roots=[Nodes(markup).nodes[0] for markup in (
            html, quality_summary_html(dict(result, filters={'sector_id':2})))]
        self.assertNotEqual(roots[0]['data-bmt-context'],roots[1]['data-bmt-context'])
        self.assertNotEqual(roots[0]['data-bmt-snapshot'],roots[1]['data-bmt-snapshot'])

    def test_unknown_still_shows_its_share_with_npf_unavailable(self):
        from src.ui.executive.marketing import quality_card_html
        html=quality_card_html(snapshot(unknown=True)['groups'][1])
        self.assertIn('Tidak dikenali: 1 kontrak (100,00%) · Rp20,00 (100,00% sisa pokok).',html)
        self.assertIn('Marketing tidak diketahui',html)
        self.assertIn('<strong>T/A</strong><span>NPF (KL/D/M)</span>',html)
