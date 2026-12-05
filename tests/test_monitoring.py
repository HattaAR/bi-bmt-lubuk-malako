"""Read-only monitoring integration; synthetic fixtures only in new test databases."""
from decimal import Decimal
from pathlib import Path
import os
import unittest
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests
from src.auth.service import read_principal
from src.auth.session import establish_session, SESSION_KEY

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1', 'Dedicated test DB required')
class MonitoringTests(unittest.TestCase):
    setUpClass = classmethod(ActiveKPIMySQLTests.setUpClass.__func__)
    portfolio = ActiveKPIMySQLTests.portfolio
    user = AuthMySQLTests.user

    def setUp(self):
        self.stored = self.portfolio([('L','100','100','0',0,0),('L','100','90','5',0,1),
                                      ('KL','100','80','0',1,0),('D','100','70','5',1,1),
                                      ('M','100','60','10',0,0),('OTHER','100','50','0',1,0)])
        self.actor, _, _ = self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self, **kwargs):
        from src.database.monitoring import get_monitoring
        return get_monitoring(connection_factory=self.factory, **kwargs)

    def app(self, user=None):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=25)
        if user is not False:
            state={};establish_session(state,read_principal(user or self.actor,connection_factory=self.factory))
            app.session_state[SESSION_KEY]=state[SESSION_KEY]
        return app.run()

    def test_summary_overlap_and_all_scope(self):
        result=self.read()
        self.assertEqual(result['summary']['contracts'],4)
        self.assertEqual(result['summary']['contracts_with_arrears'],3)
        self.assertEqual(result['summary']['npf_contracts'],3)
        self.assertEqual(result['summary']['outstanding_principal'],Decimal('300'))
        self.assertEqual(result['summary']['overdue_principal'],Decimal('20'))
        all_rows=self.read(scope='all')
        self.assertEqual(all_rows['summary']['contracts'],6)
        self.assertEqual(len({r['financing_code'] for r in all_rows['rows']}),6)
        self.assertEqual(all_rows['rows'][-1]['collectibility_code'],'UNKNOWN')

    def test_filters_combination_and_literal_search(self):
        m,s=self.stored['marketing'][0],self.stored['sectors'][1]
        result=self.read(scope='all',marketing_id=m,sector_id=s)
        self.assertEqual(result['summary']['contracts'],1)
        self.assertEqual(result['summary']['overdue_principal'],Decimal('5'))
        code=result['rows'][0]['financing_code']
        self.assertEqual(self.read(scope='all',search=code.lower())['summary']['contracts'],1)
        self.assertEqual(self.read(scope='all',search="%' OR 1=1 --")['summary']['contracts'],0)
        self.assertEqual(self.read(scope='all',condition='arrears')['summary']['contracts'],3)
        self.assertEqual(self.read(scope='all',collectibility='NPF')['summary']['contracts'],3)
        self.assertEqual(self.read(scope='all',collectibility='NPF',condition='arrears')['summary']['contracts'],2)
        self.assertEqual(self.read(scope='all',collectibility='UNKNOWN')['summary']['contracts'],1)
        self.assertEqual(self.read(scope='all',nominal_group='lt10')['summary']['contracts'],6)
        self.assertEqual(self.read(scope='all',nominal_group='gt50')['summary']['contracts'],0)
        with self.assertRaises(ValueError):
            self.read(scope='all',nominal_group='invalid_bucket')

    def test_collectibility_menu_and_row_label_read_the_database_dimension(self):
        with self.factory() as conn, conn.cursor() as cursor:
            cursor.execute("UPDATE dim_kolektibilitas SET collectibility_name=%s WHERE collectibility_code='OTHER'",
                           ('Kategori sintetis baru',))
            conn.commit()
        result = self.read(scope='all', collectibility='OTHER')
        self.assertEqual(result['summary']['contracts'], 1)
        self.assertEqual(result['rows'][0]['collectibility_label'], 'Kategori sintetis baru')
        self.assertTrue(any(option['id']=='OTHER' and option['label']=='Kategori sintetis baru'
                            for option in result['context']['collectibility']))

    def test_pagination_full_totals_order_and_missing_dates(self):
        self.portfolio([('L','100',str(100-i),str(i%3),0,0) for i in range(13)])
        a=self.read(scope='all',page_size=5)
        b=self.read(scope='all',page_size=5,page=2)
        self.assertEqual(a['summary'],b['summary'])
        self.assertEqual(a['summary']['contracts'],13)
        self.assertEqual(a['summary']['outstanding_principal'],sum(Decimal(100-i) for i in range(13)))
        self.assertEqual(a['pages'],3)
        self.assertFalse({r['financing_code'] for r in a['rows']} & {r['financing_code'] for r in b['rows']})
        amounts=[r['overdue_principal'] for r in a['rows']+b['rows']]
        self.assertEqual(amounts,sorted(amounts,reverse=True))
        self.assertEqual(self.read(scope='all',page_size=5,page=999)['page'],3)
        ordered=self.read(scope='all',sort='outstanding_desc')['rows']
        self.assertEqual([r['outstanding_principal'] for r in ordered],sorted([r['outstanding_principal'] for r in ordered],reverse=True))
        self.assertTrue(all(r['maturity_date'] is None for r in self.read(scope='all',sort='maturity_asc')['rows']))

    def test_detail_privacy_version_and_anomaly(self):
        code=self.read()['rows'][0]['financing_code']
        detail=self.read(detail_code=code)['detail']
        self.assertEqual(detail['financing_code'],code)
        self.assertEqual(detail['outstanding_principal'],Decimal('60'))
        self.assertIsNone(detail['maturity_date'])
        self.assertFalse(any('account' in key or 'rekening' in key for key in detail))
        self.portfolio()
        result=self.read(detail_code=code)
        self.assertEqual(result['detail_status'],'stale_version')
        self.assertIsNone(result['detail'])

    def test_valid_maturity_anomaly_and_zero_amounts(self):
        from datetime import date
        code=self.read()['rows'][0]['financing_code']
        fact=int(code.rsplit('-',1)[1])
        with self.factory() as conn:
            with conn.cursor() as cursor:
                for value in (date(2025,1,1),date(2026,1,1)):
                    key=int(value.strftime('%Y%m%d'))
                    cursor.execute('INSERT IGNORE INTO dim_tanggal VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (key,value,value.day,value.month,'Synthetic',1,value.year,value.isoweekday()))
                cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                               (20250101,20260101,fact))
            conn.commit()
        self.assertEqual(self.read(detail_code=code)['detail']['maturity_date'],date(2026,1,1))
        with self.factory() as conn:
            with conn.cursor() as cursor:
                cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                               (20260101,20250101,fact))
                other_code=self.read()['rows'][1]['financing_code']
                other=int(other_code.rsplit('-',1)[1])
                cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                               (20250101,20260101,other))
            conn.commit()
        detail=self.read(detail_code=code)['detail']
        self.assertTrue(detail['date_anomaly'])
        self.assertIsNone(detail['maturity_date'])
        self.assertIsNone(detail['contract_duration_days'])
        self.assertEqual(self.read(sort='maturity_asc')['rows'][0]['financing_code'],other_code)
        self.portfolio([('L','100','0','0',0,0)])
        result=self.read(scope='all')
        self.assertEqual(result['summary']['contracts'],1)
        self.assertEqual(result['summary']['outstanding_principal'],Decimal('0'))

    def test_pinned_snapshot_when_pointer_changes(self):
        from src.database.active_portfolio import current_active_publication
        def switch(cursor):
            pinned=current_active_publication(cursor)
            self.portfolio([('M','1','1','1',0,0)])
            return pinned
        with patch('src.database.monitoring.current_active_publication',side_effect=switch) as reader:
            result=self.read(scope='all')
        self.assertEqual(reader.call_count,1)
        self.assertEqual(result['publication']['dataset_version_id'],self.stored['dataset'])
        self.assertEqual(result['summary']['contracts'],6)
        self.assertTrue(all(r['financing_code'].startswith(f'PB-{self.stored["dataset"]:06d}-') for r in result['rows']))

    def test_maturity_both_directions_pagination_and_detail(self):
        from datetime import date
        self.portfolio([('L','300',str(200-i),str(i%3),0,0) for i in range(13)])
        rows=self.read(scope='all',page_size=50)['rows']
        dates=[date(y,1,1) for y in (2023,2024,2025,2026,2027)]
        with self.factory() as conn:
            with conn.cursor() as cursor:
                for value in dates:
                    cursor.execute('INSERT IGNORE INTO dim_tanggal VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
                                   (int(value.strftime('%Y%m%d')),value,1,1,'Synthetic',1,value.year,value.isoweekday()))
                for i,row in enumerate(rows):
                    maturity=[20250101,20270101,20260101,None,20230101][i%5]
                    cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                                   (20240101,maturity,int(row['financing_code'].rsplit('-',1)[1])))
            conn.commit()
        expected_summary=self.read(scope='all')['summary']
        for sort,reverse in (('maturity_asc',False),('maturity_desc',True)):
            result=self.read(scope='all',sort=sort,page_size=50)
            dated=[r['maturity_date'] for r in result['rows'] if r['maturity_date']]
            self.assertEqual(dated,sorted(dated,reverse=reverse))
            self.assertTrue(all(r['maturity_date'] is None for r in result['rows'][len(dated):]))
            combined=[]
            for page in (1,2,3):
                part=self.read(scope='all',sort=sort,page_size=5,page=page)
                self.assertEqual(part['summary'],expected_summary)
                combined.extend(row['financing_code'] for row in part['rows'])
            self.assertEqual(combined,[r['financing_code'] for r in result['rows']])
            for row in result['rows']:
                detail=self.read(detail_code=row['financing_code'])['detail']
                self.assertEqual(detail['maturity_date'],row['maturity_date'])
                if row['date_anomaly']:self.assertIsNone(detail['contract_duration_days'])
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        app.segmented_control[0].set_value('Semua Pembiayaan').run()
        for choice in ('maturity_desc','maturity_asc'):
            next(x for x in app.selectbox if x.label=='Urutkan').select(choice).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['monitor_page'],1)

    def test_no_publication_empty_and_invalid_arguments(self):
        self.assertEqual(self.read(search='NOTFOUND')['summary']['contracts'],0)
        for kwargs in ({'sort':'DROP TABLE'}, {'page':0}, {'page_size':10000}, {'collectibility':'X'}, {'detail_code':'123'}):
            with self.assertRaises(ValueError):self.read(**kwargs)
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        self.assertEqual(self.read()['status'],'no_publication')
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)
        self.assertTrue(app.info)

    def test_ui_filters_reset_pagination_access_and_failure(self):
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)
        next(x for x in app.selectbox if x.label=='Kolektibilitas').select('NPF').run()
        self.assertIn('3 kontrak', '\n'.join(x.value for x in app.caption))
        next(x for x in app.text_input if x.label=='Cari kode pembiayaan').set_value('NOTFOUND').run()
        self.assertTrue(app.info)
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_search'],'')
        app.switch_page('pages/executive/home.py').run()
        self.assertFalse(app.exception)
        app.switch_page('pages/executive/quality.py').run()
        self.assertFalse(app.exception)
        admin,_,_=self.user(('admin',))
        with self.assertRaises(ValueError):self.app(admin).switch_page('pages/executive/monitoring.py')
        direct=AppTest.from_file(str(ROOT/'pages/executive/monitoring.py')).run()
        self.assertTrue(direct.warning)
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_DRIVER')):
            app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        self.assertTrue(app.error)
        self.assertNotIn('PRIVATE_DRIVER',app.error[0].value)

    def test_cleared_required_controls_restore_valid_defaults(self):
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        for label,key,value in (('Urutkan','monitor_sort','arrears_desc'),
                                ('Tunggakan Pokok','monitor_condition','all'),
                                ('Baris per halaman','monitor_page_size',10)):
            next(x for x in app.selectbox if x.label==label).select(None).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(app.session_state[key],value)
