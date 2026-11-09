from datetime import date
import unittest
import os
from pathlib import Path
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests import test_active_kpis as fixtures,test_auth_mysql as users


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB only')
class HistoryTrendsMySQLTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=fixtures.ActiveKPIMySQLTests.portfolio
    user=users.AuthMySQLTests.user

    def setUp(self):
        with self.factory() as c:
            with c.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS n FROM dataset_publications p JOIN dataset_versions d USING(dataset_version_id) WHERE d.dataset_kind='active'");self.prior_reports=cur.fetchone()['n']
                cur.execute("SELECT COUNT(*) AS n FROM dataset_versions WHERE dataset_kind='active'");self.prior_versions=cur.fetchone()['n']
        self.stored=self.portfolio();self.executive,_,_=self.user(('executive',))
        with self.factory() as c:
            with c.cursor() as cur:
                cur.execute('SELECT source_file_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s LIMIT 1',(self.stored['dataset'],));source=cur.fetchone()['source_file_id']
                cur.execute('UPDATE source_files SET original_filename=%s WHERE source_file_id=%s',('aktif-utama.xls',source))
                cur.execute('INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name) VALUES(%s,%s,%s,%s)',(self.stored['dataset'],source,'active_primary','SQLRESULT'))
                cur.execute('INSERT INTO source_files(original_filename,stored_path,file_sha256,byte_size) VALUES(%s,%s,%s,0)',('kamus-bukan-aktif.xls','synthetic','a'*64))
                cur.execute('INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name) VALUES(%s,%s,%s,%s)',(self.stored['dataset'],cur.lastrowid,'reference_dictionary','SQLRESULT1'))
            c.commit()
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self):
        from src.database.history_trends import get_history_trends
        return get_history_trends(connection_factory=self.factory)

    def app(self,user=None):
        from src.auth.session import establish_session,SESSION_KEY
        from src.auth.service import read_principal
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25)
        state={};establish_session(state,read_principal(user or self.executive,connection_factory=self.factory))
        app.session_state[SESSION_KEY]=state[SESSION_KEY];return app.run()

    def test_real_sources_unknown_export_and_ready_inventory(self):
        with self.factory() as c:
            with c.cursor() as cur:cur.execute("INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,mapping_version,validation_rule_version,status) VALUES('active','synthetic-ready','v1','v1','v1','ready')")
            c.commit()
        r=self.read()
        self.assertEqual(len(r['reports']),self.prior_reports+1);self.assertEqual(len(r['inventory']),self.prior_versions+2)
        self.assertEqual(r['reports'][0]['contracts'],4)
        self.assertEqual([s['filename'] for s in r['reports'][0]['sources']],['aktif-utama.xls'])
        self.assertIsNone(r['reports'][0]['export_date']);self.assertFalse(r['readiness']['available'])
        from src.ui.executive.history_trends import reports_html
        html=reports_html(r['reports'],r['current'])
        self.assertIn('Belum tercatat',html);self.assertNotIn('kamus-bukan-aktif',html)
        r['reports'][0]['sources'][0]['filename']='<script>private</script>'
        self.assertNotIn('<script>private',reports_html(r['reports'],r['current']))

    def test_snapshot_once_during_pointer_change(self):
        from src.database.active_portfolio import current_active_publication
        def change(cursor):
            p=current_active_publication(cursor);self.portfolio();return p
        with patch('src.database.history_trends.current_active_publication',side_effect=change) as pointer:r=self.read()
        self.assertEqual(pointer.call_count,1)
        self.assertEqual(len(r['reports']),self.prior_reports+1);self.assertEqual(r['current']['dataset_version_id'],self.stored['dataset'])

    def test_database_is_read_only(self):
        with patch('src.database.history_trends.assess_readiness') as assess:
            def attempt(reports):
                with connection.cursor() as cur:cur.execute("INSERT INTO app_users(username,display_name) VALUES('blocked_trends','Synthetic')")
            assess.side_effect=attempt
            connection=self.factory()
            from src.database.history_trends import get_history_trends
            with self.assertRaises(pymysql.MySQLError) as error:get_history_trends(connection_factory=lambda:connection)
            self.assertEqual(error.exception.args[0],1792)

    def test_ready_only_is_not_a_published_position(self):
        from tests.mysql_support import create_test_database,get_test_connection
        from src.database.history_trends import get_history_trends
        import uuid
        fresh='bi_bmt_test_trend_empty_'+uuid.uuid4().hex[:24];create_test_database(fresh)
        factory=lambda:get_test_connection(database=fresh)
        empty=get_history_trends(connection_factory=factory)
        self.assertIsNone(empty['current']);self.assertFalse(empty['inventory']);self.assertEqual(empty['readiness']['reason'],'no_publication')
        with factory() as c:
            with c.cursor() as cur:cur.execute("INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,mapping_version,validation_rule_version,status) VALUES('active','ready-only','v1','v1','v1','ready')")
            c.commit()
        ready=get_history_trends(connection_factory=factory)
        self.assertIsNone(ready['current']);self.assertFalse(ready['reports']);self.assertEqual(len(ready['inventory']),1)

    def test_ui_disabled_comparison_guard_and_safe_failure(self):
        app=self.app();app.switch_page('pages/executive/history_trends.py').run();self.assertFalse(app.exception)
        self.assertTrue(all(s.disabled for s in app.selectbox))
        self.assertTrue(all(s.disabled for s in app.get('segmented_control')))
        self.assertTrue(any(x.label=='Lihat Kondisi Saat Ini' for x in app.get('page_link')))
        with self.assertRaises(ValueError):self.app(self.actor).switch_page('pages/executive/history_trends.py')
        direct=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'pages/executive/history_trends.py')).run();self.assertTrue(direct.warning)
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_CONNECTION')):
            app=self.app();app.switch_page('pages/executive/history_trends.py').run()
        self.assertTrue(app.error);self.assertNotIn('PRIVATE_CONNECTION',app.error[0].value)

    def test_event_dataframe_is_lazy_and_uses_current_inventory_when_open(self):
        from src.ui.executive.history_trends import event_rows
        with patch('src.ui.executive.history_trends.event_rows',wraps=event_rows) as build_rows:
            app=self.app()
            app.switch_page('pages/executive/history_trends.py').run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe),0)
            build_rows.assert_not_called()
            self.portfolio()  # A later publication must be read on opening.
            app.session_state['trend_event_history']=True
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe),1)
            self.assertEqual(len(app.dataframe[0].value),len(self.read()['inventory']))
            self.assertEqual(build_rows.call_count,1)
            app.session_state['trend_event_history']=False
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe),0)
            self.assertEqual(build_rows.call_count,1)


class TrendReadinessTests(unittest.TestCase):
    def test_never_invents_positions_or_scope_from_events_and_counts(self):
        from src.database.history_trends import assess_readiness
        report=dict(position_date=None,position_date_status='unknown',schema_version='v1',mapping_version='v1',validation_rule_version='v1',source_hashes=['same'])
        self.assertEqual(assess_readiness([])['reason'],'no_publication')
        self.assertFalse(assess_readiness([report,report])['available'])
        a={**report,'position_date':date(2026,1,31),'position_date_status':'confirmed'}
        b={**a,'position_date':date(2026,2,28),'source_hashes':['other']}
        self.assertEqual(assess_readiness([a,b])['reason'],'scope_unverified')
        self.assertEqual(assess_readiness([a,a])['distinct_confirmed_positions'],1)
        self.assertFalse(assess_readiness([{**a,'position_date_status':'inferred'},b])['available'])
        self.assertEqual(assess_readiness([a,{**b,'source_hashes':['same']}])['reason'],'repeated_source')
        self.assertEqual(assess_readiness([a,{**b,'schema_version':'v2'}])['reason'],'definitions_unverified')
        self.assertEqual(assess_readiness([a,{**b,'source_hashes':[]}])['reason'],'source_identity_missing')
