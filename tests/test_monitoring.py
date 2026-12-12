"""Read-only monitoring integration; synthetic fixtures only in new test databases."""
from decimal import Decimal
from pathlib import Path
import os
import unittest
from unittest.mock import MagicMock, patch
import pymysql
from streamlit.testing.v1 import AppTest
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests
from src.auth.service import read_principal
from src.auth.session import establish_session, SESSION_KEY

ROOT = Path(__file__).resolve().parents[1]


class MonitoringBasisWordingTests(unittest.TestCase):
    def test_monitoring_basis_explains_lancar_overlap_and_kmeans_profiles(self):
        from src.ui.executive import monitoring as ui
        with patch.object(ui, 'st') as st, patch.object(ui, 'dimension_filter'):
            st.columns.side_effect = lambda ratios, **kwargs: [MagicMock() for _ in ratios]
            st.session_state = {'monitor_maturity_status': None}
            ui.render_scopes()
            ui.controls({'marketing': [], 'sectors': [], 'collectibility': []}, publication=None)
        text = ' '.join(str(c.args[0]) for c in st.write.call_args_list)
        for phrase in (
            'tunggakan pokok positif atau kolektibilitas Kurang Lancar, Diragukan, atau Macet',
            'Kontrak Lancar dengan tunggakan juga masuk',
            'Tunggakan sebagian',
        ):
            self.assertIn(phrase, text)
        self.assertNotIn('Tunggakan parsial', text)
        caption = ' '.join(str(c.args[0]) for c in st.caption.call_args_list)
        self.assertIn('jangan menjumlahkan', caption)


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
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="false"' in node.value for node in app.get('html')))
        next(x for x in app.selectbox if x.label=='Kolektibilitas').select('NPF').run()
        self.assertIn('3 kontrak', '\n'.join(x.value for x in app.caption))
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="true"' in node.value for node in app.get('html')))
        self.assertTrue(any(p.proto.popover.label=='Filter lainnya (1)' for p in app.get('popover')))
        next(x for x in app.text_input if x.label=='Cari pembiayaan').set_value('NOTFOUND').run()
        self.assertTrue(app.info)
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_search'],'')
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="false"' in node.value for node in app.get('html')))
        self.assertTrue(any(p.proto.popover.label=='Filter lainnya' for p in app.get('popover')))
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
                                ('Tunggakan pokok','monitor_condition','all'),
                                ('Baris per halaman','monitor_page_size',10)):
            next(x for x in app.selectbox if x.label==label).select(None).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(app.session_state[key],value)

    def test_priority_segment_filtering_detail_and_auto_reset(self):
        # Build synthetic portfolio with 3 clean clusters + non-review Lancar rows
        facts = [
            ('M', '25000000', '25000000', '25000000', 0, 0),
            ('M', '20000000', '20000000', '20000000', 0, 1),
            ('D', '3000000', '3000000', '3000000', 1, 0),
            ('D', '2000000', '2000000', '2000000', 1, 1),
            ('L', '15000000', '12000000', '1200000', 0, 0),
            ('L', '10000000', '10000000', '1000000', 1, 0),
            ('L', '10000000', '8000000', '0', 0, 1),  # non-review Lancar
        ]
        stored = self.portfolio(facts)
        full = self.read(scope='all', page_size=50)
        seg = full['segmentation']
        self.assertEqual(seg['status'], 'available')
        self.assertEqual(seg['evaluated_contracts'], 6)
        self.assertIsNotNone(seg['silhouette_score'])
        self.enterContext(patch('src.services.segmentation.KMeans.fit',
                                side_effect=AssertionError('Filter must reuse snapshot segmentation')))

        counts = {}
        for key in ('major_priority', 'moderate_severe', 'partial'):
            part = self.read(scope='review', priority_segment=key, page_size=50)
            counts[key] = part['summary']['contracts']
            self.assertTrue(all(r['priority_segment_key'] == key for r in part['rows']))
            self.assertEqual(part['segment_profile']['contracts'], 6)
            self.assertEqual(part['segment_profile']['overdue_principal'], Decimal('52200000'))
            self.assertEqual([group['contracts'] for group in part['segment_profile']['groups'].values()], [2, 2, 2])
        self.assertEqual(counts, {'major_priority': 2, 'moderate_severe': 2, 'partial': 2})

        # Non-review contract has no segment key/label in list or detail
        lancar_row = next(r for r in full['rows'] if r['overdue_principal'] == 0 and r['collectibility_code'] == 'L')
        self.assertIsNone(lancar_row['priority_segment_key'])
        self.assertIsNone(self.read(scope='all', detail_code=lancar_row['financing_code'])['detail']['priority_segment_key'])

        with self.assertRaises(ValueError):
            self.read(priority_segment='invalid_segment')

        matches = self.read(search=lancar_row['financing_code'], priority_segment='major_priority')
        self.assertEqual(matches['segment_profile']['contracts'], 0)
        self.assertEqual(matches['summary']['contracts'], 0)

        # One control handles both narrowing the list and clearing only the segment.
        app = self.app()
        app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)
        self.assertEqual([widget.key for widget in app.segmented_control], ['monitor_scope'])
        self.assertTrue(next(x for x in app.button if x.label == 'Reset filter').disabled)
        from src.ui.executive.monitoring import select_segment

        def select(key):
            # AppTest cannot dispatch CCv2 DOM events. Exercise the same server callback.
            with patch('streamlit.session_state', app.session_state):
                select_segment(key)
            app.run()

        select('partial')
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_segment'], 'partial')
        self.assertTrue(any('2 kontrak</strong>' in node.value and 'Rp2.200.000,00' in node.value
                            for node in app.get('html') if 'pm-scope-summary' in node.value))
        app.text_input(key='monitor_search').set_value('PB-').run()
        from src.ui.executive.layout import MONITOR_FILTERS
        app.selectbox(key=MONITOR_FILTERS[0]).select(stored['marketing'][1]).run()
        self.assertFalse(app.exception)
        profile = self.read(marketing_id=stored['marketing'][1], search='PB-', priority_segment='partial')['segment_profile']
        self.assertEqual([group['contracts'] for group in profile['groups'].values()], [0, 2, 1])
        self.assertTrue(any('1 kontrak</strong>' in node.value and 'Rp1.000.000,00' in node.value
                            for node in app.get('html') if 'pm-scope-summary' in node.value))
        select('all')
        self.assertEqual(app.session_state[MONITOR_FILTERS[0]], stored['marketing'][1])
        self.assertEqual(app.session_state['monitor_search'], 'PB-')
        self.assertTrue(any('3 kontrak</strong>' in node.value and 'Rp6.000.000,00' in node.value
                            for node in app.get('html') if 'pm-scope-summary' in node.value))
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state[MONITOR_FILTERS[0]])
        self.assertEqual(app.session_state['monitor_search'], '')
        self.assertEqual(app.session_state['monitor_segment'], 'all')
        app.segmented_control(key='monitor_scope').set_value('Semua Pembiayaan').run()
        app.text_input(key='monitor_search').set_value('PB-').run()
        app.button(key='monitor_reset_filters').click().run()
        self.assertEqual(app.session_state['monitor_scope'], 'Semua Pembiayaan')
        self.assertEqual(app.session_state['monitor_page'], 1)
        self.assertEqual(app.session_state['monitor_search'], '')
        app.segmented_control(key='monitor_scope').set_value('Perlu Ditinjau').run()
        select('major_priority')
        app.segmented_control(key='monitor_scope').set_value('Semua Pembiayaan').run()
        self.assertTrue(app.button(key='monitor_reset_filters').disabled)
        app.segmented_control(key='monitor_scope').set_value('Perlu Ditinjau').run()
        self.assertFalse(app.button(key='monitor_reset_filters').disabled)
        app.switch_page('pages/executive/home.py').run()
        app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_segment'], 'all')

    def test_data_driven_filter_options_hide_zero_and_sort_fallbacks_last(self):
        # Set up portfolio with valid mapped dimensions, plus zero-contract unmapped & UNKNOWN rows in dim tables.
        stored = self.portfolio([
            ('L', '5000000', '4000000', '0', 0, 0),
            ('M', '25000000', '20000000', '10000000', 0, 1),
            ('D', '60000000', '55000000', '20000000', 1, 0),
        ])
        with self.factory() as conn, conn.cursor() as cur:
            cur.execute("UPDATE dim_marketing SET marketing_name='Zaki' WHERE marketing_id=%s", (stored['marketing'][0],))
            cur.execute("UPDATE dim_marketing SET marketing_name='Arif' WHERE marketing_id=%s", (stored['marketing'][1],))
            cur.execute("UPDATE dim_sektor SET sector_name='Perdagangan' WHERE sector_id=%s", (stored['sectors'][0],))
            cur.execute("UPDATE dim_sektor SET sector_name='Agribisnis' WHERE sector_id=%s", (stored['sectors'][1],))
            # Add unmapped fallback rows with 0 contracts in this publication (starts with 'B', before 'Zaki'/'Perdagangan').
            cur.execute(
                "INSERT INTO dim_marketing (reference_dataset_version_id, marketing_code, marketing_name, mapping_status) "
                "VALUES (%s, 'UNMAPPED_M', 'Belum terpetakan', 'unmapped')",
                (stored['reference'],),
            )
            unmapped_m = cur.lastrowid
            cur.execute(
                "INSERT INTO dim_sektor (reference_dataset_version_id, sector_code, sector_name, mapping_status) "
                "VALUES (%s, 'UNMAPPED_S', 'Belum terpetakan', 'unmapped')",
                (stored['reference'],),
            )
            unmapped_s = cur.lastrowid
            cur.execute(
                "INSERT IGNORE INTO dim_kolektibilitas (collectibility_code, collectibility_name, display_order) "
                "VALUES ('UNKNOWN', 'Tidak diketahui', 99)"
            )
            cur.execute("SELECT collectibility_id FROM dim_kolektibilitas WHERE collectibility_code='UNKNOWN'")
            unknown_col_id = cur.fetchone()['collectibility_id']
            conn.commit()

        # When fallback/empty options have 0 contracts, they must NOT appear in context options.
        res_review = self.read(scope='review')
        ctx_r = res_review['context']
        self.assertEqual([x['label'] for x in ctx_r['marketing']], ['Arif', 'Zaki'])
        self.assertEqual([x['label'] for x in ctx_r['sectors']], ['Agribisnis', 'Perdagangan'])
        self.assertEqual([x['id'] for x in ctx_r['collectibility']], ['D', 'M'])
        self.assertEqual([x['id'] for x in ctx_r['nominal']], ['from10to50', 'gt50'])
        self.assertEqual(ctx_r['conditions'], ['arrears'])

        # User-selected filter must NOT narrow dropdown options (depends only on publication & active tab).
        filtered = self.read(scope='review', marketing_id=stored['marketing'][0], collectibility='M')
        self.assertEqual(filtered['context'], ctx_r)

        # Now attach contracts to Belum terpetakan (marketing & sector), UNKNOWN collectibility, and NULL nominal.
        with self.factory() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id ASC LIMIT 1",
                (stored['dataset'],),
            )
            fact_id = cur.fetchone()['active_fact_id']
            cur.execute(
                "UPDATE fact_pembiayaan_aktif "
                "SET marketing_id=%s, sector_id=%s, collectibility_id=%s, original_principal=-1, overdue_principal=500000 "
                "WHERE active_fact_id=%s",
                (unmapped_m, unmapped_s, unknown_col_id, fact_id),
            )
            conn.commit()

        res_after = self.read(scope='review')
        ctx_after = res_after['context']
        # Fallbacks now have >0 contracts and MUST sit strictly at the bottom (last index), never alphabetically mid-list.
        self.assertEqual([x['label'] for x in ctx_after['marketing']], ['Arif', 'Zaki', 'Belum terpetakan'])
        self.assertEqual([x['label'] for x in ctx_after['sectors']], ['Agribisnis', 'Perdagangan', 'Belum terpetakan'])
        self.assertEqual([x['id'] for x in ctx_after['collectibility']], ['D', 'M', 'UNKNOWN'])
        self.assertEqual([x['id'] for x in ctx_after['nominal']], ['from10to50', 'gt50', 'unknown'])

    def test_popover_reset_filter_does_not_resurrect_on_reselect_marketing(self):
        from src.ui.executive.layout import MONITOR_FILTERS
        app = self.app()
        app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)

        # Select Marketing + 2 popover filters (Sektor + Kolektibilitas)
        app.selectbox(key=MONITOR_FILTERS[0]).select(self.stored['marketing'][0]).run()
        next(x for x in app.selectbox if x.label == 'Sektor').select(self.stored['sectors'][1]).run()
        next(x for x in app.selectbox if x.label == 'Kolektibilitas').select('NPF').run()
        self.assertFalse(app.exception)
        self.assertTrue(any(p.proto.popover.label == 'Filter lainnya (2)' for p in app.get('popover')))
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="true"' in node.value for node in app.get('html')))

        # Click Reset filter -> all canonical & popover widget states clear, popover epoch advances
        app.button(key='monitor_reset_filters').click().run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state[MONITOR_FILTERS[0]])
        self.assertIsNone(app.session_state[MONITOR_FILTERS[1]])
        self.assertIsNone(app.session_state['monitor_category'])
        self.assertEqual(app.session_state['_monitor_popover_epoch'], 1)
        self.assertTrue(any(p.proto.popover.label == 'Filter lainnya' for p in app.get('popover')))
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="false"' in node.value for node in app.get('html')))

        # Reselect Marketing -> Filter lainnya MUST stay at 0 active filters!
        app.selectbox(key=MONITOR_FILTERS[0]).select(self.stored['marketing'][1]).run()
        self.assertFalse(app.exception)
        self.assertIsNone(app.session_state[MONITOR_FILTERS[1]])
        self.assertIsNone(app.session_state['monitor_category'])
        self.assertTrue(any(p.proto.popover.label == 'Filter lainnya' for p in app.get('popover')))
        self.assertTrue(any('pm-extra-state' in node.value and 'data-active="false"' in node.value for node in app.get('html')))

        # Selecting a popover filter again after reset still works & syncs cleanly
        next(x for x in app.selectbox if x.label == 'Kolektibilitas').select('NPF').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_category'], 'NPF')
        self.assertTrue(any(p.proto.popover.label == 'Filter lainnya (1)' for p in app.get('popover')))
