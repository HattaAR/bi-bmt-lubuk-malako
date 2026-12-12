from datetime import date,timedelta
from decimal import Decimal
import unittest
import hashlib,json,os,tempfile
from pathlib import Path
from unittest.mock import patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests import test_active_kpis as active_fixtures,test_auth_mysql as auth_fixtures
from src.etl.active_candidate import Source


def synthetic_candidate(path):
    from src.etl.historical import classify_dates,HistoricalCandidate
    path=Path(path);path.write_bytes(b'Synthetic historical fixture only:'+str(path).encode())
    r=date(2020,1,1);rows=[]
    for i,(duration,delay,amount) in enumerate(((90,0,5000000),(90,7,10000000),(180,8,50000000),(365,31,50000001),(366,91,100000000),(90,None,3000000),(-1,1,2000000),(90,0,None))):
        realization=date(2021,1,1) if i==7 else r
        m=realization+timedelta(days=duration);completion=m+timedelta(days=delay) if delay is not None else None
        row=classify_dates(realization,m,completion)
        row.update(source_row_number=i+2,original_principal=Decimal(amount) if amount is not None else None,raw_values={})
        rows.append(row)
    return HistoricalCandidate(Source(path,'SQLRESULT',hashlib.sha256(path.read_bytes()).hexdigest(),path.stat().st_size),rows)


class HistoricalDateTests(unittest.TestCase):
    def test_median_only_for_late_records_within_filters(self):
        from src.database.historical_analysis import aggregate_historical
        from tests.historical_redesign_data import records
        rows = [dict(r, date_issues=json.dumps(r['date_issues'])) for r in records()]
        groups = aggregate_historical(rows, year=2020)['duration_groups']
        self.assertEqual([g['median_late_days'] for g in groups], [7.5, 8, 7.5, 4])
        self.assertTrue(all(g['median_late_days'] is None for g in
                            aggregate_historical(rows, year=2021)['duration_groups']))
        self.assertIsNone(aggregate_historical(rows, year=2019)['median_late_days'])

    def test_target_equal_before_after_and_invalid(self):
        from src.etl.historical import classify_dates
        r=date(2020,1,1);m=r+timedelta(days=90)
        for delta,late,days in ((-1,0,0),(0,0,0),(1,1,1),(7,1,7),(8,1,8),(30,1,30),(31,1,31),(90,1,90),(91,1,91)):
            row=classify_dates(r,m,m+timedelta(days=delta))
            self.assertEqual((row['target_late'],row['completion_delay_days']),(late,days))
            self.assertEqual(row['contract_duration_days'],90)
        for args in ((r,None,m),(None,m,m),(r,m,None),(r,r-timedelta(days=1),m),(r,m,r-timedelta(days=1))):
            row=classify_dates(*args);self.assertIsNone(row['target_late']);self.assertTrue(row['date_issues'])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated MySQL test database only')
class HistoricalMySQLTests(unittest.TestCase):
    user=auth_fixtures.AuthMySQLTests.user
    @classmethod
    def setUpClass(cls):
        active_fixtures.ActiveKPIMySQLTests.setUpClass.__func__(cls)
        from src.database.historical_schema import apply_historical_schema
        with cls.factory() as c:apply_historical_schema(c)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.candidate=synthetic_candidate(Path(self.temp.name)/'synthetic.xls')

    def load(self):
        from src.database.historical import load_historical
        return load_historical(self.candidate,admin_id=self.actor,connection_factory=self.factory)

    def publish(self):
        from src.database.historical import publish_historical
        result=self.load();return publish_historical(result['dataset_version_id'],self.actor,publish=True,connection_factory=self.factory)

    def read(self,**filters):
        from src.database.historical_analysis import get_historical_summary
        return get_historical_summary(connection_factory=self.factory,**filters)

    def test_atomic_idempotent_publish_and_immutable(self):
        from src.database.historical import publish_historical
        stored=self.load();self.assertEqual(stored['status'],'ready')
        self.assertTrue(self.load()['reused'])
        p=publish_historical(stored['dataset_version_id'],self.actor,connection_factory=self.factory)
        self.assertTrue(p['can_publish']);self.assertEqual(p['summary']['rows'],8)
        p=self.publish();self.assertEqual(p['status'],'published')
        self.assertTrue(self.load()['reused'])
        with self.factory() as c:
            with c.cursor() as cur:
                cur.execute('SELECT dataset_kind FROM current_publications');self.assertTrue(all(r['dataset_kind']=='historical' for r in cur.fetchall()))
                with self.assertRaises(pymysql.MySQLError):cur.execute('UPDATE fact_pembiayaan_historis SET target_late=0 WHERE dataset_version_id=%s',(stored['dataset_version_id'],))
            c.rollback()
        self.assertTrue(publish_historical(stored['dataset_version_id'],self.actor,publish=True,connection_factory=self.factory)['reused'])

    def test_summary_boundaries_and_exclusions(self):
        self.publish();r=self.read()
        self.assertEqual((r['contracts'],r['on_time'],r['late']),(6,2,4))
        self.assertEqual([b['contracts'] for b in r['delays']],[1,1,1,1])
        self.assertEqual(r['quality']['excluded_dates'],2)
        self.assertEqual(sum(g['contracts'] for g in r['duration_groups']),6)
        self.assertEqual(self.read(year=2021)['contracts'],1)
        self.assertEqual(self.read(nominal='menengah')['contracts'],2) # 10m and 50m inclusive
        self.assertEqual(self.read(nominal='tinggi')['contracts'],2)
        self.assertEqual(self.read(duration='90')['contracts'],3)
        self.assertEqual(self.read(year=2020,duration='90',nominal='menengah')['contracts'],1)
        self.assertEqual(self.read(nominal='mikro')['quality']['unassignable_filters'],1)
        self.assertEqual(self.read(year=1990)['status'],'empty_selection')
        for f in ({'year':True},{'duration':'fake'},{'nominal':'risk'}):
            with self.assertRaises(ValueError):self.read(**f)

    def test_rollback_admin_guard_and_empty_dates(self):
        from src.database.historical import load_historical,publish_historical
        from src.database.historical import _insert
        calls=[]
        def failing(*args,**kwargs):
            calls.append(1)
            if len(calls)==5:raise RuntimeError('Synthetic fail')
            return _insert(*args,**kwargs)
        with self.factory() as c:
            with c.cursor() as cur:cur.execute('SELECT COUNT(*) AS n FROM dataset_versions');before=cur.fetchone()['n']
        with patch('src.database.historical._insert',side_effect=failing):
            with self.assertRaises(RuntimeError):self.load()
        with self.factory() as c:
            with c.cursor() as cur:cur.execute('SELECT COUNT(*) AS n FROM dataset_versions');self.assertEqual(cur.fetchone()['n'],before)
        stored=self.load()
        executive,_,_=self.user(('executive',))
        with self.assertRaises(ValueError):publish_historical(stored['dataset_version_id'],executive,publish=True,connection_factory=self.factory)
        # No current pointer fallback to ready candidates.
        with self.factory() as c:
            with c.cursor() as cur:cur.execute("DELETE FROM current_publications WHERE dataset_kind='historical'")
            c.commit()
        self.assertEqual(self.read()['status'],'no_publication')
        self.candidate.rows=self.candidate.rows[5:7]
        self.candidate.source=Source(self.candidate.source.path,'OTHER_SHEET',self.candidate.source.sha256,self.candidate.source.byte_size)
        invalid=load_historical(self.candidate,admin_id=self.actor,connection_factory=self.factory)
        self.assertEqual(invalid['status'],'invalid')
        with self.assertRaises(ValueError):publish_historical(invalid['dataset_version_id'],self.actor,publish=True,connection_factory=self.factory)

    def test_ui_filters_guard_and_snapshot(self):
        from src.auth.service import read_principal
        from src.auth.session import establish_session,SESSION_KEY
        self.publish();user,_,_=self.user(('executive',))
        state={}
        with patch('src.auth.service.get_connection',self.factory),patch('src.auth.actions.get_connection',self.factory):
            establish_session(state,read_principal(user,connection_factory=self.factory))
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25);app.session_state[SESSION_KEY]=state[SESSION_KEY];app.run()
            app.switch_page('pages/executive/historical.py').run();self.assertFalse(app.exception)
            page_html=' '.join(x.value for x in app.get('html'))
            self.assertIn('Penyelesaian Menurut Durasi Kontrak',page_html)
            for removed in ('Simulasi Cakupan','LightGBM','hi-coverage'):
                self.assertNotIn(removed,page_html)
            self.assertEqual(len(app.segmented_control),0)
            next(s for s in app.selectbox if s.label=='Tahun realisasi').select(2020).run()
            next(s for s in app.selectbox if s.label=='Durasi kontrak').select('90').run()
            next(s for s in app.selectbox if s.label=='Nominal pembiayaan').select('menengah').run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Reset filter').click().run()
            self.assertIsNone(app.session_state['historical_year']);self.assertIsNone(app.session_state['historical_duration']);self.assertIsNone(app.session_state['historical_nominal'])
            admin_state={};establish_session(admin_state,read_principal(self.actor,connection_factory=self.factory))
            admin=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'));admin.session_state[SESSION_KEY]=admin_state[SESSION_KEY];admin.run()
            with self.assertRaises(ValueError):admin.switch_page('pages/executive/historical.py')
        direct=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'pages/executive/historical.py')).run();self.assertTrue(direct.warning)
        from src.database.historical_analysis import aggregate_historical
        with patch('src.database.historical_analysis.aggregate_historical',wraps=aggregate_historical) as aggregate:
            r=self.read();self.assertEqual(aggregate.call_count,1)
            self.assertEqual(r['contracts'],6)

    def test_read_only_and_stable_snapshot_during_new_publication(self):
        self.publish()
        from src.database.historical_analysis import aggregate_historical
        old=self.read()['publication']['publication_id']
        def change(rows,**filters):
            from src.database.historical import load_historical,publish_historical
            candidate=synthetic_candidate(Path(self.temp.name)/'another.xls');candidate.rows=candidate.rows[:1]
            new=load_historical(candidate,admin_id=self.actor,connection_factory=self.factory)
            publish_historical(new['dataset_version_id'],self.actor,publish=True,connection_factory=self.factory)
            return aggregate_historical(rows,**filters)
        with patch('src.database.historical_analysis.aggregate_historical',side_effect=change):result=self.read()
        self.assertEqual(result['publication']['publication_id'],old);self.assertEqual(result['contracts'],6)
        self.assertEqual(self.read()['contracts'],1)
        from src.database.historical_analysis import get_historical_summary
        connection=self.factory()
        def attempt(rows,**filters):
            with connection.cursor() as cursor:cursor.execute("INSERT INTO app_users(username,display_name) VALUES('blocked_historical','Synthetic')")
        with patch('src.database.historical_analysis.aggregate_historical',side_effect=attempt):
            with self.assertRaises(pymysql.MySQLError) as error:get_historical_summary(connection_factory=lambda:connection)
        self.assertEqual(error.exception.args[0],1792)

    def test_failed_publication_retains_old_pointer_and_ready_candidate(self):
        from src.database.historical import load_historical,publish_historical,_insert
        previous=self.publish()
        candidate=synthetic_candidate(Path(self.temp.name)/'replacement.xls');candidate.rows=candidate.rows[:2]
        stored=load_historical(candidate,admin_id=self.actor,connection_factory=self.factory)
        def fail_after_insert(cursor,table,values):
            identifier=_insert(cursor,table,values)
            if table=='dataset_publications':raise RuntimeError('Synthetic publication failure')
            return identifier
        with patch('src.database.historical._insert',side_effect=fail_after_insert):
            with self.assertRaises(RuntimeError):publish_historical(stored['dataset_version_id'],self.actor,publish=True,connection_factory=self.factory)
        self.assertEqual(self.read()['publication']['publication_id'],previous['publication_id'])
        with self.factory() as c:
            with c.cursor() as cur:
                cur.execute('SELECT status FROM dataset_versions WHERE dataset_version_id=%s',(stored['dataset_version_id'],));self.assertEqual(cur.fetchone()['status'],'ready')
                cur.execute('SELECT COUNT(*) AS n FROM dataset_publications WHERE dataset_version_id=%s',(stored['dataset_version_id'],));self.assertEqual(cur.fetchone()['n'],0)

    def test_historical_dropdown_options_only_include_populated_buckets_without_shrinking_on_filter(self):
        from datetime import date
        from src.database.historical_analysis import aggregate_historical
        rows = [
            dict(realization_date=date(2024, 1, 1), original_principal=Decimal('5000000'),
                 contract_duration_days=60, eligible=1, target_late=0, completion_delay_days=0, date_issues='[]'),
            dict(realization_date=date(2025, 1, 1), original_principal=Decimal('80000000'),
                 contract_duration_days=400, eligible=1, target_late=1, completion_delay_days=10, date_issues='[]'),
        ]
        base = aggregate_historical(rows)
        self.assertEqual(base['years'], [2025, 2024])
        self.assertEqual(base['durations'], ['90', 'gt365'])
        self.assertEqual(base['nominals'], ['mikro', 'tinggi'])
        # Active user filter must NOT narrow dropdown choices so users can freely switch.
        filtered = aggregate_historical(rows, year=2024, duration='90', nominal='mikro')
        self.assertEqual(filtered['years'], base['years'])
        self.assertEqual(filtered['durations'], base['durations'])
        self.assertEqual(filtered['nominals'], base['nominals'])
