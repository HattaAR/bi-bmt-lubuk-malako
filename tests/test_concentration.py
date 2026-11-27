"""Concentration calculations/UI with writes restricted to new test databases."""
from decimal import Decimal
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests
from src.auth.service import read_principal
from src.auth.session import establish_session,SESSION_KEY

ROOT=Path(__file__).resolve().parents[1]


class TreemapGeometryTests(unittest.TestCase):
    def test_exact_proportions_no_overlap_and_zero_groups(self):
        from src.ui.executive.treemap import treemap_rectangles
        weights=[(1,Decimal('60')),(2,Decimal('30')),(3,Decimal('7')),(4,Decimal('3')),(5,Decimal('0'))]
        rects=treemap_rectangles(weights)
        self.assertEqual(len(rects),4)
        for rect in rects:
            self.assertAlmostEqual(rect['width']*rect['height'],dict(weights)[rect['id']]/100,places=25)
            self.assertGreaterEqual(rect['x'],0);self.assertGreaterEqual(rect['y'],0)
            self.assertLessEqual(rect['x']+rect['width'],1);self.assertLessEqual(rect['y']+rect['height'],1)
        self.assertAlmostEqual(sum(r['width']*r['height'] for r in rects),Decimal(1),places=25)
        for i,a in enumerate(rects):
            for b in rects[i+1:]:
                overlap_x=min(a['x']+a['width'],b['x']+b['width'])-max(a['x'],b['x'])
                overlap_y=min(a['y']+a['height'],b['y']+b['height'])-max(a['y'],b['y'])
                self.assertTrue(overlap_x<=0 or overlap_y<=0)
        self.assertFalse(treemap_rectangles([(1,Decimal(0))]))
        with self.assertRaises(ValueError):treemap_rectangles([(1,Decimal(-1))])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test DB required')
class ConcentrationTests(unittest.TestCase):
    setUpClass=classmethod(ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio=ActiveKPIMySQLTests.portfolio
    user=AuthMySQLTests.user

    def setUp(self):
        self.stored=self.portfolio()
        self.actor,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self,**filters):
        from src.database.concentration import get_concentration
        return get_concentration(connection_factory=self.factory,**filters)

    def app(self,user=None):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=25)
        if user is not False:
            state={};establish_session(state,read_principal(user or self.actor,connection_factory=self.factory))
            app.session_state[SESSION_KEY]=state[SESSION_KEY]
        return app.run()

    def test_group_totals_shares_and_weighted_npf(self):
        result=self.read()
        self.assertEqual(result['totals']['active_contracts'],4)
        self.assertEqual(result['totals']['outstanding_principal'],Decimal('200'))
        self.assertEqual(result['totals']['npf_percent'],Decimal('50'))
        groups={r['id']:r for r in result['groups']}
        a,b=[groups[i] for i in self.stored['sectors']]
        self.assertEqual(a['kpis']['outstanding_principal'],Decimal('120'))
        self.assertEqual(b['kpis']['outstanding_principal'],Decimal('80'))
        self.assertEqual(a['outstanding_share_percent'],Decimal('60'))
        self.assertEqual(b['outstanding_share_percent'],Decimal('40'))
        self.assertEqual(a['kpis']['npf_outstanding'],Decimal('20'))
        self.assertEqual(b['kpis']['npf_percent'],Decimal('100'))
        self.assertEqual(sum(g['kpis']['overdue_principal'] for g in groups.values()),result['totals']['overdue_principal'])
        self.assertEqual(sum(g['contract_share_percent'] for g in groups.values()),Decimal('100'))
        # Equal source labels must not merge different dimension IDs.
        self.assertEqual(len(groups),2)

    def test_marketing_and_filter_intersection(self):
        m,s=self.stored['marketing'][0],self.stored['sectors'][1]
        result=self.read(group_by='marketing')
        groups={r['id']:r for r in result['groups']}
        self.assertEqual(groups[m]['kpis']['outstanding_principal'],Decimal('130'))
        self.assertEqual(groups[m]['outstanding_share_percent'],Decimal('65'))
        for filters,total in (({'marketing_id':m},Decimal('130')),({'sector_id':s},Decimal('80')),
                              ({'marketing_id':m,'sector_id':s},Decimal('30'))):
            result=self.read(**filters)
            self.assertEqual(result['totals']['outstanding_principal'],total)
            self.assertEqual(sum(r['outstanding_share_percent'] for r in result['groups']),Decimal('100'))

    def test_metric_ties_empty_and_zero(self):
        result=self.read(metric='contracts')
        self.assertEqual(len(result['largest']),2)
        self.assertEqual([g['share_percent'] for g in result['groups']],[Decimal('50'),Decimal('50')])
        empty=self.read(marketing_id=18446744073709551615)
        self.assertEqual(empty['status'],'empty_selection')
        self.assertFalse(empty['metric_available'])
        self.portfolio([('L','100','0','0',0,0),('KL','100','0','1',1,1)])
        zero=self.read()
        self.assertFalse(zero['metric_available'])
        self.assertIsNone(zero['totals']['npf_percent'])
        self.assertTrue(all(r['share_percent'] is None for r in zero['groups']))
        self.assertTrue(self.read(metric='contracts')['metric_available'])

    def test_unknown_mapping_collectibility_and_negative_weights(self):
        self.stored=self.portfolio([('OTHER','100','60','2',0,0),('M','100','40','1',1,1)])
        with self.factory() as conn:
            with conn.cursor() as cursor:
                cursor.execute("UPDATE dim_sektor SET mapping_status='unmapped' WHERE sector_id=%s",(self.stored['sectors'][0],))
            conn.commit()
        result=self.read()
        self.assertEqual(result['totals']['active_contracts'],2)
        self.assertIsNone(result['totals']['npf_percent'])
        self.assertTrue(any(g['mapping_status']=='unmapped' for g in result['groups']))
        self.assertTrue(any(g['npf_reason']=='unknown_collectibility' for g in result['groups']))
        from src.ui.executive.concentration import concentration_html
        markup=concentration_html(result)
        self.assertIn('belum terpetakan',markup)
        self.assertIn('NPF belum lengkap: kolektibilitas tidak dikenali.',markup)
        self.portfolio([('L','100','-10','0',0,0),('M','100','20','0',1,1)])
        negative=self.read()
        self.assertEqual(negative['totals']['outstanding_principal'],Decimal('10'))
        self.assertFalse(negative['metric_available'])
        self.assertEqual(negative['metric_reason'],'negative_weights')

    def test_snapshot_once_and_bad_reference(self):
        from src.database.active_portfolio import current_active_publication
        def switch(cursor):
            current=current_active_publication(cursor)
            self.portfolio([('M','1','1','1',0,0)])
            return current
        with patch('src.database.concentration.current_active_publication',side_effect=switch) as pointer:
            result=self.read()
        self.assertEqual(pointer.call_count,1)
        self.assertEqual(result['publication']['dataset_version_id'],self.stored['dataset'])
        self.assertEqual(result['totals']['outstanding_principal'],Decimal('200'))
        from src.database.active_kpis import KPIDataError
        newest=self.portfolio()
        with self.factory() as conn:
            with conn.cursor() as cursor:
                cursor.execute('UPDATE fact_pembiayaan_aktif SET sector_id=%s WHERE dataset_version_id=%s',
                               (self.stored['sectors'][0],newest['dataset']))
            conn.commit()
        with self.assertRaises(KPIDataError):self.read()

    def test_no_publication_and_validation(self):
        for filters in ({'group_by':'DROP TABLE'},{'metric':'risk'},{'marketing_id':True}):
            with self.assertRaises(ValueError):self.read(**filters)
        with self.factory() as conn:
            with conn.cursor() as cursor:cursor.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            conn.commit()
        self.assertEqual(self.read()['status'],'no_publication')
        app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertFalse(app.exception)
        self.assertTrue(app.info)

    def test_drilldown_scope_and_changed_publication(self):
        from src.database.monitoring import get_monitoring
        result=self.read(marketing_id=self.stored['marketing'][0])
        group=result['groups'][0]
        scope=dict(marketing_id=self.stored['marketing'][0],sector_id=group['id'],scope='all',
                   expected_publication_id=result['publication']['publication_id'],connection_factory=self.factory)
        detail=get_monitoring(**scope)
        self.assertEqual(detail['summary']['contracts'],group['kpis']['active_contracts'])
        self.assertEqual(detail['summary']['outstanding_principal'],group['kpis']['outstanding_principal'])
        self.portfolio()
        stale=get_monitoring(**scope)
        self.assertEqual(stale['status'],'stale_scope')
        self.assertFalse(stale['rows'])

    def test_read_only_transaction(self):
        def attempt(cursor,*args,**kwargs):
            cursor.execute("INSERT INTO app_users(username,display_name) VALUES('blocked_insert','Synthetic')")
        with patch('src.database.concentration._aggregate_groups',side_effect=attempt):
            with self.assertRaises(pymysql.MySQLError) as error:self.read()
        self.assertEqual(error.exception.args[0],1792)

    def test_ui_filters_reset_controls_and_guard(self):
        app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertFalse(app.exception)
        next(x for x in app.selectbox if x.label=='Marketing').select(self.stored['marketing'][0]).run()
        next(x for x in app.selectbox if x.label=='Sektor').select(self.stored['sectors'][1]).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['executive_sector'],self.stored['sectors'][1])
        # Stage four replaces the old sector/marketing treemap controls with
        # dimension tabs and two non-duplicating horizontal distributions.
        self.assertFalse(any(x.label=='Kelompokkan berdasarkan' for x in app.selectbox))
        rendered=''.join(e.value for e in app.get('html'))
        self.assertIn('Distribusi sisa pokok',rendered)
        self.assertIn('Tunggakan pokok per kelompok',rendered)
        self.assertNotIn('cn-treemap',rendered)
        self.assertEqual(app.selectbox(key='concentration_selected_group').value,str(self.stored['sectors'][1]))
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertIsNone(app.session_state['executive_marketing'])
        self.assertIsNone(app.session_state['executive_sector'])
        admin,_,_=self.user(('admin',))
        with self.assertRaises(ValueError):self.app(admin).switch_page('pages/executive/concentration.py')
        direct=AppTest.from_file(str(ROOT/'pages/executive/concentration.py')).run()
        self.assertTrue(direct.warning)
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_DRIVER')):
            app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertTrue(app.error)
        self.assertNotIn('PRIVATE_DRIVER',app.error[0].value)
