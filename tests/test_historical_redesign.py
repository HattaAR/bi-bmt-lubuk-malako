"""Historical redesign contracts and isolated read-only/snapshot integration."""
from datetime import date
from decimal import Decimal
from functools import partial
from html.parser import HTMLParser
import json
import os
import unittest
from unittest.mock import patch
from tests.historical_redesign_data import records,publish_fixture
from src.database.historical_analysis import aggregate_historical,get_historical_summary,duration_group,nominal_group


def summary(rows=None,**filters):
    result=aggregate_historical([dict(r,date_issues=json.dumps(r['date_issues'])) for r in (records() if rows is None else rows)],**filters)
    return dict(result,publication={'publication_id':1,'dataset_version_id':2},filters=filters)


class Nodes(HTMLParser):
    def __init__(self,html):super().__init__();self.nodes=[];self.feed(html)
    def handle_starttag(self,tag,attrs):self.nodes.append(dict(attrs))


class HistoricalPresentationTests(unittest.TestCase):
    def test_median_rate_and_record_count_have_separate_values_per_group(self):
        from src.ui.executive.historical import analysis_html
        html = analysis_html(summary())
        self.assertNotIn('Rincian Durasi Kontrak', html)
        self.assertIn('<h3>Penyelesaian Menurut Durasi Kontrak</h3>', html)
        self.assertIn('Median hari terlambat', html)
        self.assertRegex(html, r'class="hi-stat hi-late-rate">[^<]*<span[^>]*>[^<]+</span>\s*<strong>35,71%</strong>')
        self.assertRegex(html, r'class="hi-stat hi-median">[^<]*<span[^>]*>[^<]+</span>\s*<strong>8 hari</strong>')
        self.assertRegex(html, r'class="hi-stat hi-records">[^<]*<span[^>]*>[^<]+</span>\s*<strong>14</strong>')
        self.assertNotIn('n=14', html)
        self.assertIn('hi-avg-line', html)
        empty = analysis_html(summary(year=1900))
        self.assertRegex(empty, r'class="hi-stat hi-median">[^<]*<span[^>]*>[^<]+</span>\s*<strong>—</strong>')
        only_on_time = analysis_html(summary(year=2021))
        self.assertRegex(only_on_time, r'class="hi-stat hi-median">[^<]*<span[^>]*>[^<]+</span>\s*<strong>—</strong>')

    def test_duration_filter_renders_focus_and_muted_context_with_average_line(self):
        from src.ui.executive.historical import analysis_html
        r = summary(duration='90')
        self.assertEqual(r['contracts'], 14)
        html = analysis_html(r)
        self.assertEqual(html.count('data-focus="active"'), 1)
        self.assertEqual(html.count('data-context="muted"'), 3)
        self.assertIn('hi-group-focused', html)
        self.assertIn('hi-group-muted', html)
        self.assertIn('hi-avg-line', html)
        self.assertIn('Menyorot durasi terpilih', html)

    def test_stack_uses_each_groups_eligible_denominator_and_exact_counts(self):
        from src.ui.executive.historical import analysis_html
        r=summary();nodes=Nodes(analysis_html(r)).nodes
        tracks=[n for n in nodes if 'hi-stacked' in n.get('class','').split()]
        self.assertEqual(len(tracks),4)
        for track,g in zip(tracks,r['duration_groups']):
            self.assertEqual(int(track['data-denominator']),g['contracts'])
            self.assertIn(str(g['contracts'])+' record',track['title'])
        segments=[n for n in nodes if 'hi-segment' in n.get('class','').split()]
        for g in r['duration_groups']:
            part=[n for n in segments if n['data-group']==g['key']]
            self.assertEqual(sum(int(n['data-contracts']) for n in part),g['contracts'])
            self.assertEqual(sum(Decimal(n['data-share']) for n in part),Decimal(100))
        self.assertIn('data-bmt-motion="historical"',analysis_html(r))

    def test_no_fake_percent_or_segment_for_empty_and_single_outcome(self):
        from src.ui.executive.historical import analysis_html
        for year,css in ((2021,'hi-on'),(2022,'hi-late')):
            nodes=Nodes(analysis_html(summary(year=year))).nodes
            segments=[n for n in nodes if 'hi-segment' in n.get('class','').split()]
            self.assertTrue(segments)
            self.assertTrue(all(css in n['class'] and Decimal(n['data-share'])==100 for n in segments))
        for r in (summary(year=1990),summary(year=2023)):
            self.assertFalse(any('hi-segment' in n.get('class','').split() for n in Nodes(analysis_html(r)).nodes))
            self.assertEqual(sum('data-bmt-history-stack' in n for n in Nodes(analysis_html(r)).nodes),4)
            self.assertIn('Tidak ada record layak',analysis_html(r))
            self.assertIsNone(r['late_percent'])

    def test_partitions_and_original_duration_nominal_boundaries(self):
        r=summary();q=r['quality']
        self.assertEqual(q['source_rows'],q['in_scope']+q['excluded_filters']+q['unassignable_filters'])
        self.assertEqual(q['in_scope'],r['contracts']+q['excluded_dates'])
        self.assertEqual(q['excluded_dates'],3)
        self.assertEqual([duration_group(n) for n in (0,90,91,180,181,365,366)],['90','90','180','180','365','365','gt365'])
        self.assertEqual([nominal_group(Decimal(n)) for n in ('9999999.99','10000000','50000000','50000000.01')],['mikro','menengah','menengah','tinggi'])
        self.assertEqual(summary(nominal='menengah')['quality']['unassignable_filters'],1)


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated database opt-in required')
class HistoricalReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_active_kpis import ActiveKPIMySQLTests
        ActiveKPIMySQLTests.setUpClass.__func__(cls)
    def setUp(self):self.current=publish_fixture(self.factory,self.actor)
    def read(self,**filters):return get_historical_summary(connection_factory=self.factory,**filters)

    def test_filters_reconcile_with_service_and_keep_exclusions(self):
        for f in ({},{'year':2021},{'duration':'90'},{'nominal':'menengah'},{'year':2020,'duration':'180','nominal':'menengah'}):
            actual=self.read(**f);expected=summary(**f)
            for key in ('contracts','late','on_time','late_percent','duration_groups','quality'):self.assertEqual(actual[key],expected[key])

    def test_snapshot_stays_pinned_during_publication_pointer_change(self):
        def change(rows,**filters):
            publish_fixture(self.factory,self.actor,records()[:1])
            return aggregate_historical(rows,**filters)
        with patch('src.database.historical_analysis.aggregate_historical',side_effect=change):result=self.read()
        self.assertEqual(result['publication']['publication_id'],self.current['historical_publication'])
        self.assertEqual(result['contracts'],summary()['contracts'])
        self.assertEqual(self.read()['contracts'],1)

    def test_read_only_and_no_publication_no_active_fallback(self):
        import pymysql
        connection=self.factory()
        def write(rows,**filters):
            with connection.cursor() as q:q.execute("INSERT INTO app_users(username,display_name) VALUES('must_reject','Synthetic')")
        with patch('src.database.historical_analysis.aggregate_historical',side_effect=write):
            with self.assertRaises(pymysql.MySQLError):get_historical_summary(connection_factory=lambda:connection)
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='historical'")
            c.commit()
        self.assertEqual(self.read()['status'],'no_publication')

    def test_ui_guard_filter_reset_and_safe_failure(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        from src.auth.service import read_principal
        from src.auth.session import establish_session,SESSION_KEY
        from tests.test_auth_mysql import AuthMySQLTests
        import pymysql
        root=Path(__file__).resolve().parents[1]
        user,_,_=AuthMySQLTests.user(self,('executive',))
        state={};establish_session(state,read_principal(user,connection_factory=self.factory))
        with patch('src.auth.service.get_connection',self.factory),patch('src.auth.actions.get_connection',self.factory):
            app=AppTest.from_file(str(root/'app.py'),default_timeout=25);app.session_state[SESSION_KEY]=state[SESSION_KEY]
            app.run().switch_page('pages/executive/historical.py').run();self.assertFalse(app.exception)
            page_html=' '.join(x.value for x in app.get('html'))
            self.assertNotIn('Simulasi Cakupan',page_html)
            self.assertNotIn('LightGBM',page_html)
            self.assertEqual(len(app.segmented_control),0)
            next(s for s in app.selectbox if s.label=='Tahun realisasi').select(2021).run()
            next(s for s in app.selectbox if s.label=='Durasi kontrak').select('90').run()
            next(b for b in app.button if b.label=='Reset filter').click().run()
            self.assertIsNone(app.session_state['historical_year']);self.assertIsNone(app.session_state['historical_duration'])
            admin={};establish_session(admin,read_principal(self.actor,connection_factory=self.factory))
            denied=AppTest.from_file(str(root/'app.py'));denied.session_state[SESSION_KEY]=admin[SESSION_KEY];denied.run()
            with self.assertRaises(ValueError):denied.switch_page('pages/executive/historical.py')
            with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_DRIVER')):
                app.run();self.assertTrue(app.error);self.assertNotIn('PRIVATE_DRIVER',app.error[0].value)
        self.assertTrue(AppTest.from_file(str(root/'pages/executive/historical.py')).run().warning)
