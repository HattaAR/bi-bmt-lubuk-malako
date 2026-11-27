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
    def test_tooltip_keeps_own_denominator_counts_and_exact_currency(self):
        from src.ui.executive.marketing import composition_html, OUTSTANDING
        html=composition_html(snapshot(), OUTSTANDING)
        plotted=[n for n in Nodes(html).nodes if 'data-bmt-stage-bar' in n]
        row=next(n for n in plotted if n['data-bmt-visual-key']=='1:L')
        self.assertIn('Rp90,00',row['title']);self.assertIn('90,00%',row['title'])
        self.assertIn('2 kontrak aktif · Rp100,00', html)
        self.assertNotIn('<Nama panjang',html);self.assertIn('&lt;Nama panjang',html)
        self.assertIn('Marketing tidak diketahui',html)

    def test_composition_metric_changes_animation_scope_but_keeps_snapshot_context(self):
        from src.ui.executive.marketing import composition_html, COUNT, OUTSTANDING
        result=snapshot()
        roots=[Nodes(composition_html(result, metric)).nodes[0] for metric in (COUNT, OUTSTANDING)]
        self.assertEqual(roots[0]['data-bmt-context'],roots[1]['data-bmt-context'])
        self.assertNotEqual(roots[0]['data-bmt-snapshot'],roots[1]['data-bmt-snapshot'])

    def test_zero_unknown_and_empty_have_no_false_ratio_or_reference(self):
        from src.ui.executive.marketing import composition_html, OUTSTANDING
        result=snapshot(zero=True);html=composition_html(result, OUTSTANDING)
        self.assertNotIn('data-bmt-stage-bar',html);self.assertIn('Sisa pokok nol',html)
        unknown=snapshot(unknown=True)
        self.assertIn('Tidak dikenali: Rp20,00. Porsi 100,00%.',composition_html(unknown,OUTSTANDING))
        result['groups']=[]
        self.assertNotIn('mk-composition-row',composition_html(result, OUTSTANDING))
