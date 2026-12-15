"""Summary presentation and DB scope invariants, only synthetic fixtures."""
from datetime import date
from decimal import Decimal
import os
import re
import unittest
from unittest.mock import patch
from src.database.active_kpis import _summarize
from src.ui.executive.portfolio_summary import charts_html,kpi_html,open_monitoring
from tests.svg_support import chart_svg
from src.ui.shared.header import report_label


def example(groups=None):
    return _summarize({'publication_id':10,'dataset_version_id':20,'report_name':'Laporan sintetis',
        'position_date':None,'position_date_status':'unknown'},
        {'marketing_id':3,'sector_id':4},groups if groups is not None else [
            dict(category=c,contracts=n,original_principal=Decimal('100'),outstanding_principal=Decimal(v),
                 overdue_principal=Decimal(a),contracts_with_arrears=1 if Decimal(a)>0 else 0)
            for c,n,v,a in [('L',2,'170','10'),('KL',1,'70','0'),('D',1,'50','10'),('M',2,'100','50')]])


class SummaryTextTests(unittest.TestCase):
    def test_one_row_per_category_pairs_the_two_scoped_shares(self):
        data=example();html=charts_html(data)
        rows = re.findall(r'<tr data-category="([^"]+)">(.*?)</tr>', html, re.S)
        self.assertEqual([category for category, _ in rows], ['L', 'KL', 'D', 'M'])
        lancar = rows[0][1]
        self.assertIn('2 kontrak', lancar)
        self.assertIn('33,33% dari total 6 kontrak', lancar)
        self.assertIn('Rp170,00', lancar)
        self.assertIn('43,59% dari total Rp390,00', lancar)
        self.assertIn('Acuan pemantauan NPF 5%', html)
        self.assertIn('Melewati batas: Rp200,50', html)
        self.assertIn('Total sisa pokok KL/D/M: <strong>Rp220,00</strong>', html)
        self.assertIn('title="Acuan pemantauan NPF 5%: Rp19,50 dari total sisa pokok Rp390,00. Melewati batas: Rp200,50."', html)
        self.assertIn('title="Total sisa pokok KL/D/M: Rp220,00."', html)
        self.assertNotIn('Gabungan KL/D/M', html)
        self.assertNotIn('56,41% sisa pokok', html)
        self.assertNotIn('ps-composition-heading', html)
        self.assertNotIn('KL/D/M: <strong>4 kontrak</strong>', html)
        self.assertNotIn('(66,67%)', html)
        donut = chart_svg(html, 'ps-donut')
        segments = {arc.get('data-category'): Decimal(arc.get('data-share'))
                    for arc in donut.findall('{*}circle') if arc.get('data-category')}
        self.assertAlmostEqual(segments['L'], Decimal(170)/390*100)
        self.assertAlmostEqual(sum(segments.values()), Decimal(100))
        self.assertLess(Decimal(next(arc for arc in donut.findall('{*}circle') if arc.get('data-category')=='L')
                                .get('stroke-dasharray').split()[0]), segments['L'])
        self.assertIn('NPF (KL/D/M)', html)
        self.assertIn('class="ps-ring-badge ps-ring-badge-above"', html)
        self.assertIn('data-bmt-quality-donut', html)
        self.assertIn('data-bmt-final="56,41%"', html)
        self.assertNotIn('56,41%', kpi_html(data))
        self.assertNotIn('56,41%', html.split('<table class="ps-comparison"', 1)[1])
        self.assertNotIn('<p>Porsi terhadap total',html)
        self.assertNotIn('<p>',kpi_html(data))

    def test_lancar_only_shows_within_reference_and_zero_numerator(self):
        data = example([dict(category='L', contracts=3, original_principal=Decimal('300'),
                             outstanding_principal=Decimal('300'), overdue_principal=Decimal('0'), contracts_with_arrears=0)])
        kpis = kpi_html(data)
        html = charts_html(data)
        self.assertEqual(kpis.count('class="bmt-kpi ps-kpi"'), 3)
        self.assertIn('data-bmt-stage-card', kpis)
        self.assertIn('class="ps-ring-badge ps-ring-badge-within"', html)
        self.assertIn('Aman (≤ 5%)', html)
        self.assertIn('Ruang aman: Rp15,00', html)
        self.assertIn('Total sisa pokok KL/D/M: <strong>Rp0,00</strong>', html)
        self.assertEqual((kpis + html).count('data-bmt-final="0,00%"'), 1)

    def test_npf_percentage_appears_only_once_across_kpis_and_composition(self):
        # 427-style ratio: 4.00% NPF must appear solely inside the donut center.
        data = example([
            dict(category='L', contracts=20, original_principal=Decimal('2400'),
                 outstanding_principal=Decimal('2400'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
            dict(category='KL', contracts=1, original_principal=Decimal('40'),
                 outstanding_principal=Decimal('40'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
            dict(category='D', contracts=1, original_principal=Decimal('30'),
                 outstanding_principal=Decimal('30'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
            dict(category='M', contracts=1, original_principal=Decimal('30'),
                 outstanding_principal=Decimal('30'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
        ])
        kpis = kpi_html(data)
        html = charts_html(data)
        combined = kpis + html
        self.assertNotIn('4,00%', kpis)
        self.assertEqual(combined.count('data-bmt-final="4,00%"'), 1)
        self.assertIn('<span>NPF (KL/D/M)</span>', combined)
        self.assertIn('Aman (≤ 5%)', combined)
        self.assertIn('Acuan pemantauan NPF 5%', combined)
        self.assertIn('Ruang aman: Rp25,00', combined)
        self.assertIn('title="Acuan pemantauan NPF 5%: Rp125,00 dari total sisa pokok Rp2.500,00. Ruang aman: Rp25,00."', combined)
        self.assertIn('Total sisa pokok KL/D/M: <strong>Rp100,00</strong>', combined)
        ring_col = combined.split('<div class="ps-ring-col">', 1)[1].split('<table class="ps-comparison"', 1)[0]
        self.assertNotIn('kontrak', ring_col)
        self.assertNotIn('13,04%', ring_col)
        self.assertNotIn('4,00%', combined.split('<table class="ps-comparison"', 1)[1])

    def test_kpi_context_uses_scoped_ratio_and_exact_npf_for_reference(self):
        data=example()
        kpis = kpi_html(data)
        self.assertEqual(kpis.count('class="bmt-kpi ps-kpi"'), 3)
        self.assertIn('17,95% dari sisa pokok', kpis)
        self.assertNotIn('NPF', kpis)
        self.assertNotIn('Acuan pemantauan NPF', kpis)
        self.assertNotIn('56,41%', kpis)
        composition = charts_html(data)
        self.assertIn('Acuan pemantauan NPF 5%', composition)
        self.assertIn('Waspada (&gt; 5%)', composition)
        exact_five = example([
            dict(category='L', contracts=1, original_principal=Decimal('95000'),
                 outstanding_principal=Decimal('95000'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
            dict(category='KL', contracts=1, original_principal=Decimal('5000'),
                 outstanding_principal=Decimal('5000'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
        ])
        exact_five_html = charts_html(exact_five)
        self.assertIn('Aman (≤ 5%)', exact_five_html)
        self.assertIn('Tepat di batas 5,00%', exact_five_html)
        self.assertNotIn('Ruang aman:', exact_five_html)
        self.assertEqual(exact_five_html.count('data-bmt-final="5,00%"'), 1)
        just_above = example([
            dict(category='L', contracts=1, original_principal=Decimal('94999'),
                 outstanding_principal=Decimal('94999'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
            dict(category='KL', contracts=1, original_principal=Decimal('5001'),
                 outstanding_principal=Decimal('5001'), overdue_principal=Decimal('0'), contracts_with_arrears=0),
        ])
        just_above_html = charts_html(just_above)
        self.assertIn('Waspada (&gt; 5%)', just_above_html)
        self.assertIn('Melewati batas: Rp1,00', just_above_html)
        self.assertEqual(just_above_html.count('data-bmt-final="5,00%"'), 1)
        data['kpis']['npf_percent']=None
        unavailable = charts_html(data)
        self.assertIn('Acuan pemantauan NPF 5%', unavailable)
        self.assertIn('Status batas belum tersedia untuk cakupan ini', unavailable)
        self.assertNotIn('ps-ring-badge', unavailable)
        self.assertNotIn('Aman (≤ 5%)', unavailable)
        self.assertNotIn('Waspada (&gt; 5%)', unavailable)

    def test_zero_empty_unknown_and_missing_not_fabricated(self):
        for data in (example([]),example([dict(category='L',contracts=1,original_principal=Decimal(0),
                    outstanding_principal=Decimal(0),overdue_principal=Decimal(0),contracts_with_arrears=0)])):
            self.assertIsNone(data['kpis']['npf_percent'])
            kpis = kpi_html(data)
            self.assertEqual(kpis.count('class="bmt-kpi ps-kpi"'), 3)
            self.assertIn('Rasio dari sisa pokok belum tersedia', kpis)
            html=charts_html(data)
            self.assertIn('T/A',html)
            self.assertIn('Acuan pemantauan NPF 5%', html)
            self.assertIn('Status batas belum tersedia untuk cakupan ini', html)
            self.assertNotIn('ps-ring-badge', html)
            self.assertNotIn('Aman (≤ 5%)', html)
            self.assertNotIn('Waspada (&gt; 5%)', html)
            self.assertTrue(all(arc.get('data-category') is None for arc in chart_svg(html,'ps-donut').findall('{*}circle')))
        unknown=example([dict(category='UNKNOWN',contracts=1,original_principal=Decimal(10),
                    outstanding_principal=Decimal(10),overdue_principal=Decimal(0),contracts_with_arrears=0)])
        self.assertEqual(unknown['npf_reason'],'unknown_collectibility')
        unknown_html = charts_html(unknown)
        self.assertIn('Tidak dikenali', unknown_html)
        self.assertIn('T/A', unknown_html)
        self.assertIn('Acuan pemantauan NPF 5%', unknown_html)
        self.assertIn('Status batas belum tersedia untuk cakupan ini', unknown_html)
        self.assertNotIn('ps-ring-badge', unknown_html)
        self.assertNotIn('Aman (≤ 5%)', unknown_html)
        self.assertNotIn('Waspada (&gt; 5%)', unknown_html)
        absent=_summarize(None,{},[])
        self.assertIn('—', kpi_html(absent))
        self.assertNotIn('data-bmt-count="0',kpi_html(absent))

    def test_readable_report_names_hide_technical_identity(self):
        self.assertEqual(report_label({'report_name':'active-candidate:'+'a'*64}),'')
        self.assertEqual(report_label({'report_name':'Laporan Juli 2026'}),'Laporan Juli 2026')

    def test_position_requires_confirmation_and_source_text_is_escaped(self):
        from src.ui.shared import header as ui
        data=example();data['publication'].update(report_name='<b>Laporan</b>',position_date=date(2026,7,31))
        for status,expected in (('confirmed','Tanggal posisi: 31 Juli 2026'),('unknown','Tanggal posisi belum dikonfirmasi')):
            data['publication']['position_date_status']=status
            with patch.object(ui.st,'html') as render:
                ui.page_header('Ringkasan Portofolio',publication=data['publication'],show_position=True)
            html=render.call_args.args[0]
            self.assertIn(expected,html);self.assertIn('&lt;b&gt;Laporan&lt;/b&gt;',html)
            self.assertNotIn('<b>Laporan</b>',html)
            flag='true' if status=='confirmed' else 'false'
            self.assertIn(f'<span class="bmt-position-pill" data-confirmed="{flag}">{expected}</span>',html)

    def test_drilldown_retains_dimensions_clears_stale_context_and_uses_real_predicates(self):
        from src.ui.executive import portfolio_summary as ui
        from src.ui.executive.layout import MONITOR_FILTERS, SUMMARY_FILTERS
        for kind,condition,category in (('arrears','arrears','L'),('npf','all','NPF'),('review','all',None),
                                        ('unknown_arrears','arrears','UNKNOWN')):
            state={'_simulation_monitor_return':{'old':True}, SUMMARY_FILTERS[0]: 99}
            with patch.object(ui,'page_guard') as guard,patch.object(ui.st,'session_state',state),\
                    patch('src.ui.executive.monitoring.st.session_state',state),patch.object(ui.st,'switch_page') as switch:
                open_monitoring(example(),kind)
                guard.assert_called_once_with('executive');switch.assert_called_once()
            self.assertEqual((state[MONITOR_FILTERS[0]],state[MONITOR_FILTERS[1]]),(3,4))
            self.assertEqual(state[SUMMARY_FILTERS[0]], 99)
            self.assertEqual(state['monitor_scope'],'Perlu Ditinjau')
            self.assertEqual(state['monitor_condition'],condition);self.assertEqual(state['monitor_category'],category)
            self.assertEqual(state['monitor_expected_publication'],10)
            self.assertNotIn('_simulation_monitor_return',state)


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Separate MySQL fixture only')
class SummaryDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_active_kpis import ActiveKPIMySQLTests
        ActiveKPIMySQLTests.setUpClass.__func__(cls)
    from tests.test_active_kpis import ActiveKPIMySQLTests as _Base
    portfolio=_Base.portfolio

    def test_union_formula_filters_and_all_components_share_publication(self):
        from src.database.active_kpis import get_active_kpis
        stored=self.portfolio([('L','100','90','0',0,0),('L','100','80','10',0,1),
            ('KL','100','70','0',1,0),('M','100','60','30',1,1),('D','100','50','10',0,0),('M','100','40','20',1,0)])
        result=get_active_kpis(include_context=True,connection_factory=self.factory)
        self.assertEqual(result['kpis']['active_contracts'],6)
        self.assertEqual(result['kpis']['outstanding_principal'],Decimal(390))
        self.assertEqual(result['kpis']['overdue_principal'],Decimal(70))
        self.assertEqual(result['kpis']['npf_outstanding'],Decimal(220))
        self.assertAlmostEqual(result['kpis']['npf_percent'],Decimal(220)/Decimal(390)*100)
        self.assertEqual(result['kpis']['contracts_with_arrears'],4)
        self.assertEqual(result['npf_contracts'],4)
        self.assertEqual(result['context']['review']['total'],5)
        self.assertNotEqual(result['context']['review']['total'],8)
        self.assertEqual({row['code']:row['contracts_with_arrears'] for row in result['composition']},
                         {'L':1,'KL':0,'D':1,'M':2,'UNKNOWN':0})
        self.assertEqual(sum(r['contracts'] for r in result['composition']),6)
        # Independent fixture totals, not expectations recomputed by the service.
        for m,s,contracts,outstanding,arrears,npf,union in (
                (0,None,3,'220','20','50',2),(1,None,3,'170','50','170',3),
                (None,0,4,'250','30','160',3),(0,0,2,'140','10','50',1)):
            scoped=get_active_kpis(include_context=True,connection_factory=self.factory,
                marketing_id=stored['marketing'][m] if m is not None else None,
                sector_id=stored['sectors'][s] if s is not None else None)
            self.assertEqual(scoped['publication']['publication_id'],stored['publication'])
            k=scoped['kpis']
            self.assertEqual((k['active_contracts'],k['outstanding_principal'],k['overdue_principal'],k['npf_outstanding']),
                (contracts,Decimal(outstanding),Decimal(arrears),Decimal(npf)))
            self.assertEqual(scoped['context']['review']['total'],union)


if __name__=='__main__':unittest.main()
