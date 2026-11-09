"""Behavior contracts for the concentration presentation; synthetic values only."""
from decimal import Decimal
from html.parser import HTMLParser
import unittest
from src.ui.executive.concentration import concentration_html


def sample(metric='outstanding',values=('90','10','0')):
    groups=[]
    for i,value in enumerate(values):
        k=dict(active_contracts=1,outstanding_principal=Decimal(value),overdue_principal=Decimal('1'),npf_outstanding=Decimal('0'),npf_percent=Decimal('0'))
        groups.append(dict(id=i+1,label='<Usaha panjang & aman>' if i==0 else 'UNKNOWN',mapping_status='mapped' if i==0 else 'unmapped',kpis=k,npf_reason=None,share_percent=Decimal(value) if metric=='outstanding' else Decimal(100)/3))
    return dict(metric=metric,group_by='sector',publication={'publication_id':1},filters={},groups=groups,
                totals=dict(active_contracts=3,outstanding_principal=sum(Decimal(x) for x in values),overdue_principal=Decimal('3'),npf_outstanding=Decimal('0'),npf_percent=Decimal('0')),
                largest=[1],metric_available=any(Decimal(x)>0 for x in values) if metric=='outstanding' else True)


class Tiles(HTMLParser):
    def __init__(self,html):
        super().__init__();self.tiles=[];self.feed(html)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'cn-tile' in attrs.get('class','').split():self.tiles.append(attrs)


class ConcentrationRedesignTests(unittest.TestCase):
    def test_summary_and_visible_tile_shares_have_exact_counter_targets(self):
        html=concentration_html(sample())
        self.assertIn('data-bmt-final="Rp100,00"',html)
        self.assertIn('data-bmt-final="90,00%"',html)
        self.assertIn('data-bmt-final="10,00%"',html)
        self.assertIn('data-bmt-prefix="Rp"',html)
        # Table values remain static and complete; no per-row counter cascade.
        table=html.split('<table>')[1].split('</table>')[0]
        self.assertNotIn('data-bmt-count',table)

    def test_zero_has_legend_and_table_but_no_false_area(self):
        html=concentration_html(sample());tiles=Tiles(html).tiles
        self.assertEqual([t['data-pick'] for t in tiles],['1','2'])
        self.assertIn('data-group="3"',html)
        self.assertIn('belum terpetakan',html)
        self.assertIn('&lt;Usaha panjang &amp; aman&gt;',html)
        self.assertNotIn('<Usaha panjang',html)
        self.assertIn('Rp100,00',html)

    def test_metric_changes_identity_units_and_geometry_without_changing_context(self):
        outstanding=concentration_html(sample());contracts=concentration_html(sample('contracts'))
        self.assertEqual(len(Tiles(contracts).tiles),3)
        self.assertIn('data-bmt-motion="concentration"',outstanding)
        self.assertIn('data-group-by="sector"',contracts)
        parser=HTMLParser()
        import re
        context=lambda html:re.search('data-bmt-context="([^"]+)"',html).group(1)
        snapshot=lambda html:re.search('data-bmt-snapshot="([^"]+)"',html).group(1)
        self.assertEqual(context(outstanding),context(contracts))
        self.assertNotEqual(snapshot(outstanding),snapshot(contracts))
        self.assertIn('1 kontrak',Tiles(contracts).tiles[0]['title'])
        self.assertIn('100,00%',outstanding)

    def test_zero_and_empty_do_not_invent_graph_or_largest_group(self):
        result=sample(values=('0','0','0'));result['largest']=[]
        html=concentration_html(result)
        self.assertFalse(Tiles(html).tiles)
        self.assertIn('Belum dapat ditentukan',html)
        result['groups']=[];result['totals']['active_contracts']=0
        self.assertIn('Tidak ada kontrak',concentration_html(result))
