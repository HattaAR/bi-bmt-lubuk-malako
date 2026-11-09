"""Presentation contracts; all KPI formulas stay in existing services."""
from decimal import Decimal
from html.parser import HTMLParser
import unittest


def snapshot(zero=False,unknown=False):
    from src.database.active_kpis import _summarize
    from src.database.concentration import _rollup
    rows=[];groups=[]
    for i,items in enumerate([[('L','90'),('KL','10')],[('M','20')]]):
        group=[]
        for code,value in items:
            group.append(dict(category='UNKNOWN' if unknown and i==1 else code,contracts=1,contracts_with_arrears=1,
                original_principal=Decimal('100'),outstanding_principal=Decimal('0') if zero else Decimal(value),overdue_principal=Decimal('1')))
        summary=_summarize({'position_date':None},{},group)
        groups.append(dict(id=i+1,label='<Nama panjang & aman>' if i==0 else 'UNKNOWN',mapping_status='mapped' if i==0 else 'unmapped',kpis=summary['kpis'],npf_reason=summary['npf_reason']))
        rows+=group
    total=_summarize({'position_date':None},{},_rollup(rows))
    return dict(publication={'publication_id':7},filters={},groups=groups,totals=total['kpis'],npf_reason=total['npf_reason'])


class Nodes(HTMLParser):
    def __init__(self,html):super().__init__();self.nodes=[];self.feed(html)
    def handle_starttag(self,tag,attrs):self.nodes.append(dict(attrs))


class MarketingRedesignTests(unittest.TestCase):
    def test_tooltip_keeps_own_denominator_counts_and_exact_currency(self):
        from src.ui.executive.marketing import marketing_html
        result=snapshot();html=marketing_html(result)
        rows=[n for n in Nodes(html).nodes if 'mk-chart-row' in n.get('class','').split()]
        row=next(n for n in rows if n['data-pick']=='1')
        self.assertIn('Rp10,00',row['title']);self.assertIn('Rp100,00',row['title'])
        self.assertIn('2 kontrak',row['title'])
        self.assertNotIn('<Nama panjang',html);self.assertIn('&lt;Nama panjang',html)
        self.assertIn('belum terpetakan',html)

    def test_weighted_reference_and_metric_identity_share_data_context(self):
        from src.ui.executive.marketing import marketing_html
        result=snapshot();npf=marketing_html(result);arrears=marketing_html(result,'arrears')
        reference=next(n for n in Nodes(npf).nodes if n.get('class')=='mk-reference')
        self.assertEqual(Decimal(reference['data-value']),result['totals']['npf_percent'])
        self.assertEqual(result['totals']['npf_percent'],Decimal(25))
        self.assertNotEqual(result['totals']['npf_percent'],sum(g['kpis']['npf_percent'] for g in result['groups'])/2)
        roots=[next(n for n in Nodes(h).nodes if n.get('class')=='mk-root') for h in (npf,arrears)]
        self.assertEqual(roots[0]['data-bmt-context'],roots[1]['data-bmt-context'])
        self.assertNotEqual(roots[0]['data-bmt-snapshot'],roots[1]['data-bmt-snapshot'])
        self.assertNotIn('class="mk-point"',arrears)
        self.assertIn('Kontrak Menunggak',arrears)

    def test_zero_unknown_and_empty_have_no_false_ratio_or_reference(self):
        from src.ui.executive.marketing import marketing_html
        for result in (snapshot(zero=True),snapshot(unknown=True)):
            html=marketing_html(result)
            self.assertNotIn('class="mk-reference"',html)
            self.assertTrue('tidak tersedia' in html or 'belum lengkap' in html)
        result=snapshot(zero=True)
        self.assertNotIn('class="mk-point"',marketing_html(result))
        result['groups']=[]
        self.assertIn('Tidak ada kontrak',marketing_html(result))
