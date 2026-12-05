"""Calendar maturity semantics, independent expected counts and exact amounts."""
from datetime import date,timedelta
from decimal import Decimal
from html.parser import HTMLParser
import unittest,os
from unittest.mock import patch


class MaturityRulesTests(unittest.TestCase):
    def test_columns_use_chronological_groups_and_proportional_heights(self):
        from src.services.maturity import summarize
        from src.ui.executive.maturity import charts_html

        class Columns(HTMLParser):
            def __init__(self, html):
                super().__init__()
                self.columns = []
                self.heights = []
                self.feed(html)

            def handle_starttag(self, tag, attrs):
                a = dict(attrs)
                if tag == 'li' and 'data-group' in a:
                    self.columns.append((a['data-group'], int(a['data-count']), Decimal(a['data-amount'])))
                if a.get('class') == 'mt-column-bar':
                    self.heights.append(Decimal(a['style'].removeprefix('--mt-height:').removesuffix('%')))

        position = date(2026, 7, 24)
        publication = dict(position_date=position, position_date_status='confirmed')
        records = [
            dict(outstanding_principal=Decimal(amount), maturity_date=position + timedelta(days=days),
                 realization_date=date(2020, 1, 1), collectibility_code='L')
            for days, amount in ((91, '400.08'), (-1, '200.04'), (61, '100.02'), (30, '300.06'), (31, '200.04'))
        ]
        html = charts_html(summarize(records, publication))
        columns = Columns(html)
        self.assertEqual(columns.columns, [
            ('overdue', 1, Decimal('200.04')), ('next30', 1, Decimal('300.06')),
            ('next60', 1, Decimal('200.04')), ('next90', 1, Decimal('100.02')),
            ('later', 1, Decimal('400.08')),
        ])
        self.assertEqual(columns.heights, [Decimal(n) for n in (50, 75, 50, 25, 100)])
        self.assertIn('Rp400,08', html)
        self.assertIn('1 kontrak', html)
        larger = dict(records[0], outstanding_principal=Decimal('500000.00'))
        html = charts_html(summarize([larger], publication))
        self.assertIn('<strong>Rp500 ribu</strong>', html)
        self.assertIn('Sisa pokok Rp500.000,00.', html)

    def test_page_copy_keeps_dates_labels_and_amounts(self):
        from src.services.maturity import summarize
        from src.ui.executive.maturity import charts_html, kpis_html
        from src.ui.shared.header import page_header
        publication = dict(position_date=date(2026, 7, 24), position_date_status='confirmed',
                           report_name='Admin ?')
        result = summarize([dict(outstanding_principal=Decimal('100.01'),
                                maturity_date=date(2026, 7, 24), realization_date=date(2020, 1, 1))],
                           publication)
        result['publication'] = publication
        with patch('src.ui.shared.header.st.html') as render:
            page_header('Jatuh Tempo Pembiayaan',publication=publication,show_position=True)
        self.assertIn('Tanggal posisi: 24 Juli 2026', render.call_args.args[0])
        self.assertNotIn('Admin ?', render.call_args.args[0])
        kpis = kpis_html(result)
        self.assertIn('Jatuh tempo pada tanggal laporan', kpis)
        self.assertIn('Sisa pokok Rp100,01', kpis)
        charts = charts_html(result)
        self.assertIn('Sisa pokok menurut jatuh tempo', charts)
        self.assertIn('Kolektibilitas kontrak yang sudah lewat jatuh tempo', charts)
        self.assertIn('data-active-title="Kolektibilitas — Lewat jatuh tempo"', charts)
        self.assertIn('data-group="due" data-count="1" data-amount="100.01"', charts)
        self.assertNotIn('has-selection', charts)
        self.assertNotIn('is-active', charts)
        self.assertNotIn('<p>', charts)

    def test_cross_filter_panels_render_all_groups_and_collectibility_breakdowns(self):
        from src.services.maturity import summarize
        from src.ui.executive.maturity import charts_html

        position = date(2026, 7, 24)
        publication = dict(position_date=position, position_date_status='confirmed')
        records = [
            dict(outstanding_principal=Decimal('50000000'), maturity_date=position - timedelta(days=10), realization_date=date(2024, 1, 1), collectibility_code='M'),
            dict(outstanding_principal=Decimal('20000000'), maturity_date=position + timedelta(days=10), realization_date=date(2024, 1, 1), collectibility_code='L'),
            dict(outstanding_principal=Decimal('10000000'), maturity_date=position + timedelta(days=15), realization_date=date(2024, 1, 1), collectibility_code='KL'),
            dict(outstanding_principal=Decimal('5000000'), maturity_date=position + timedelta(days=45), realization_date=date(2024, 1, 1), collectibility_code='UNKNOWN'),
            dict(outstanding_principal=Decimal('80000000'), maturity_date=position + timedelta(days=120), realization_date=date(2024, 1, 1), collectibility_code='L'),
        ]
        summary = summarize(records, publication)
        html = charts_html(summary)
        self.assertNotIn('<p>', html)
        self.assertNotIn('has-selection', html)
        self.assertNotIn('is-active', html)
        self.assertIn('Kolektibilitas kontrak yang sudah lewat jatuh tempo', html)
        self.assertIn('data-active-title="Kolektibilitas — Lewat jatuh tempo"', html)
        for group_key, expected_title in (
            ('next30', 'Kolektibilitas — Akan jatuh tempo 1–30 hari'),
            ('next60', 'Kolektibilitas — Akan jatuh tempo 31–60 hari'),
            ('next90', 'Kolektibilitas — Akan jatuh tempo 61–90 hari'),
            ('later', 'Kolektibilitas — Akan jatuh tempo &gt;90 hari'),
        ):
            self.assertIn(f'data-group="{group_key}"', html)
            self.assertIn(f'data-panel-group="{group_key}"', html)
            self.assertIn(expected_title, html)
        self.assertIn('data-group="overdue" data-count="1" data-amount="50000000" role="button" tabindex="0" aria-pressed="false"', html)
        self.assertIn('data-group="next30" data-count="2" data-amount="30000000" role="button" tabindex="0" aria-pressed="false"', html)
        self.assertIn('<div class="mt-panel-view" data-panel-group="overdue"', html)
        self.assertIn('<div class="mt-panel-view" data-panel-group="next30" hidden>', html)
        self.assertIn('1 kontrak · Rp20,00 juta', html)
        self.assertIn('Tidak ada kontrak jatuh tempo pada kelompok ini dalam cakupan filter saat ini.', html)
        next60_block = html.split('data-panel-group="next60"', 1)[1].split('data-panel-group="next90"', 1)[0]
        self.assertIn('Tidak dikenali', next60_block)
        next30_block = html.split('data-panel-group="next30"', 1)[1].split('data-panel-group="next60"', 1)[0]
        self.assertNotIn('Tidak dikenali', next30_block)
        self.assertIn('<span>Rp20,00 juta</span>', next30_block)

        active_html = charts_html(summary, active_group='overdue')
        self.assertIn('mt-column-series has-selection', active_html)
        self.assertIn('class="mt-column is-active" data-group="overdue"', active_html)
        self.assertIn('aria-pressed="true"', active_html)
        self.assertIn('Kolektibilitas — Lewat jatuh tempo', active_html)

    def test_one_coverage_caption_reports_actual_separate_exclusions(self):
        from src.services.maturity import summarize
        from src.ui.executive.maturity import coverage
        position = date(2026, 7, 24)
        publication = dict(position_date=position, position_date_status='confirmed')
        record = dict(outstanding_principal=Decimal('420000000'), maturity_date=position,
                      realization_date=date(2020, 1, 1))
        with patch('src.ui.executive.maturity.st.caption') as caption:
            coverage(summarize([record], publication))
            caption.assert_not_called()
            coverage(summarize([record, dict(record, maturity_date=None),
                                dict(record, outstanding_principal=Decimal(0)),
                                dict(record, outstanding_principal=None)], publication))
            caption.assert_called_once()
        text = caption.call_args.args[0]
        for piece in ('1 dari 4 kontrak dianalisis', 'Rp420.000.000,00',
                      'tanggal jatuh tempo', '1 kontrak dengan sisa pokok nol',
                      '1 kontrak dengan sisa pokok tidak tersedia atau tidak valid'):
            self.assertIn(piece, text)

    def test_presentation_unknown_and_zero_do_not_invent_time_results(self):
        from src.ui.executive.maturity import charts_html,kpis_html
        from src.services.maturity import summarize
        unknown=summarize([],dict(position_date=None,position_date_status='unknown'))
        self.assertEqual(charts_html(unknown),'');self.assertNotIn('0 kontrak',kpis_html(unknown))
        confirmed=summarize([],dict(position_date=date(2024,1,1),position_date_status='confirmed'))
        self.assertIn('Rp0,00',kpis_html(confirmed))
    def test_all_calendar_boundaries_and_leap_year(self):
        from src.services.maturity import classify
        p=date(2024,3,1)
        expected={-366:('overdue','late_more'),-365:('overdue','late_365'),-181:('overdue','late_365'),
            -180:('overdue','late_180'),-91:('overdue','late_180'),-90:('overdue','late_90'),
            -61:('overdue','late_90'),-60:('overdue','late_60'),-31:('overdue','late_60'),
            -30:('overdue','late_30'),-1:('overdue','late_30'),0:('due',None),
            1:('next30',None),30:('next30',None),31:('next60',None),60:('next60',None),
            61:('next90',None),90:('next90',None),91:('later',None)}
        for days,groups in expected.items():
            self.assertEqual(classify(p+timedelta(days=days),p),groups)
        self.assertEqual(classify(date(2024,2,29),p),('overdue','late_30'))
        self.assertEqual(classify(date(2027,1,1),date(2026,12,31)),('next30',None))

    def test_exclusions_reconcile_without_zero_imputation(self):
        from src.services.maturity import summarize
        p=dict(position_date=date(2024,3,1),position_date_status='confirmed')
        base=dict(outstanding_principal=Decimal('100.01'),maturity_date=date(2024,2,29),realization_date=date(2020,1,1),collectibility_code='L')
        rows=[base,dict(base,collectibility_code='UNKNOWN',maturity_date=p['position_date']),
            dict(base,maturity_date=None),dict(base,realization_date=None),dict(base,maturity_date=date(2019,1,1)),
            dict(base,outstanding_principal=Decimal(0)),dict(base,outstanding_principal=None),
            dict(base,outstanding_principal=Decimal('-1')),dict(base,outstanding_principal=Decimal('NaN'))]
        r=summarize(rows,p)
        self.assertEqual(r['coverage'],dict(source_records=9,analyzed_records=2,zero_outstanding_records=1,
            invalid_outstanding_records=3,excluded_date_records=3,known_positive_outstanding=Decimal('500.05'),
            excluded_date_outstanding=Decimal('300.03')))
        self.assertEqual(sum(g['contracts'] for g in r['groups']),2)
        self.assertEqual(sum(g['outstanding_principal'] for g in r['groups']),Decimal('200.02'))
        self.assertTrue(r['reconciliation_passed'])
        self.assertEqual(r['aging'][0]['categories']['L']['contracts'],1)
        for bad in (None,'2024-03-01',date(2024,3,1)):
            publication=dict(p,position_date=bad,position_date_status='unknown')
            unknown=summarize(rows,publication)
            self.assertEqual(unknown['status'],'position_unconfirmed');self.assertEqual(unknown['groups'],[])

    def test_empty_zero_and_invalid_dates(self):
        from src.services.maturity import summarize
        p=dict(position_date=date(2024,3,1),position_date_status='confirmed')
        self.assertEqual(summarize([],p)['status'],'empty_selection')
        r=summarize([dict(outstanding_principal=Decimal(0))],p)
        self.assertEqual(r['status'],'no_eligible_records')
        self.assertTrue(all(g['outstanding_principal']==0 for g in r['groups']))
        for bad in ('2024-02-31',None):
            r=summarize([dict(outstanding_principal=Decimal(1),maturity_date=bad,realization_date=date(2020,1,1))],p)
            self.assertEqual(r['coverage']['excluded_date_records'],1)
        for amount in (None,1.0,'100',Decimal('-1'),Decimal('Infinity'),Decimal('.001')):
            r=summarize([dict(outstanding_principal=amount,maturity_date=date(2024,3,1),realization_date=date(2020,1,1))],p)
            self.assertEqual(r['coverage']['invalid_outstanding_records'],1)
            self.assertEqual(r['coverage']['analyzed_records'],0)
        for delta in (-1,0,1):
            r=summarize([dict(outstanding_principal=Decimal(1),maturity_date=p['position_date']+timedelta(days=delta),realization_date=date(2020,1,1))],p)
            self.assertEqual(sum(g['contracts'] for g in r['groups']),1)
            self.assertTrue(r['reconciliation_passed'])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Synthetic database only')
class MaturityDatabaseTests(unittest.TestCase):
    from tests.test_monitoring import MonitoringTests as _Base
    setUpClass=classmethod(_Base.setUpClass.__func__)
    portfolio=_Base.portfolio
    user=_Base.user
    app=_Base.app

    def setUp(self):
        from tests.maturity_support import install_fixture
        self.stored=install_fixture(self)
        self.actor,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def test_groups_drilldown_and_pagination_reconcile(self):
        from src.database.maturity import get_maturity
        from src.database.monitoring import get_monitoring
        r=get_maturity(connection_factory=self.factory)
        self.assertEqual(r['coverage']['analyzed_records'],19)
        self.assertEqual(r['coverage']['excluded_date_records'],2)
        self.assertEqual(r['coverage']['zero_outstanding_records'],1)
        self.assertEqual([g['contracts'] for g in r['groups']],[11,1,2,2,2,1])
        self.assertEqual(sum(g['outstanding_principal'] for g in r['groups']),Decimal('1900'))
        for group in r['groups']+r['aging']:
            rows=get_monitoring(scope='all',maturity_group=group['key'],expected_publication_id=r['publication']['publication_id'],
                page_size=5,connection_factory=self.factory)
            self.assertEqual(rows['summary']['contracts'],group['contracts'])
            self.assertEqual(rows['summary']['outstanding_principal'],group['outstanding_principal'])
            codes=[]
            for page in range(1,rows['pages']+1):
                codes.extend(x['financing_code'] for x in get_monitoring(scope='all',maturity_group=group['key'],
                    expected_publication_id=r['publication']['publication_id'],page_size=5,page=page,connection_factory=self.factory)['rows'])
            self.assertEqual(len(codes),len(set(codes)))
        scoped=get_maturity(marketing_id=self.stored['marketing'][0],sector_id=self.stored['sectors'][0],connection_factory=self.factory)
        self.assertEqual(sum(g['contracts'] for g in scoped['groups']),10)
        linked=get_monitoring(scope='all',marketing_id=self.stored['marketing'][0],sector_id=self.stored['sectors'][0],
            maturity_group='overdue',expected_publication_id=r['publication']['publication_id'],connection_factory=self.factory)
        self.assertEqual(linked['summary']['contracts'],6)

    def test_monitoring_status_and_badges_follow_the_confirmed_position(self):
        from src.database.monitoring import get_monitoring
        common = dict(scope='all', connection_factory=self.factory)
        result = get_monitoring(**common, maturity_status='overdue', page_size=5)
        self.assertEqual((result['summary']['contracts'], result['pages']), (11, 3))
        self.assertTrue(all(row['maturity_overdue_days'] > 0 for row in result['rows']))
        self.assertEqual(get_monitoring(**common, maturity_status='next30')['summary']['contracts'], 2)
        self.assertEqual(get_monitoring(**common, maturity_status='upcoming')['summary']['contracts'], 7)
        self.assertEqual(get_monitoring(**common, maturity_status='due')['summary']['contracts'], 1)
        rows = get_monitoring(**common, page_size=50)['rows']
        self.assertEqual(sum(row['maturity_overdue_days'] is not None for row in rows), 11)
        choice = next(row for row in rows if row['maturity_overdue_days'] == 366)
        detail = get_monitoring(**common, detail_code=choice['financing_code'])['detail']
        self.assertEqual(detail['maturity_aging'], 'late_more')
        self.assertIsNone(next(row for row in rows if row['date_anomaly'])['maturity_overdue_days'])

        self.portfolio([('L','100','100','0',0,0)])
        self.assertEqual(get_monitoring(**common, maturity_status='overdue')['status'], 'position_unconfirmed')
        self.assertIsNone(get_monitoring(**common)['rows'][0]['maturity_overdue_days'])

    def test_unknown_position_stale_version_snapshot_and_guard(self):
        from src.database.maturity import get_maturity
        from src.database.monitoring import get_monitoring
        from src.database.active_portfolio import current_active_publication
        from src.auth.actions import read_maturity
        from src.auth.session import establish_session,AccessDenied
        from src.auth.service import read_principal
        p=get_maturity(connection_factory=self.factory)['publication']
        def change(cursor):
            value=current_active_publication(cursor);self.portfolio([('L','1','1','0',0,0)]);return value
        with patch('src.database.maturity.current_active_publication',side_effect=change) as pointer:
            pinned=get_maturity(connection_factory=self.factory)
        self.assertEqual(pointer.call_count,1);self.assertEqual(pinned['publication']['publication_id'],p['publication_id'])
        self.assertEqual(pinned['coverage']['analyzed_records'],19)
        self.assertEqual(get_maturity(connection_factory=self.factory)['status'],'position_unconfirmed')
        current=get_maturity(connection_factory=self.factory)['publication']
        unconfirmed=get_monitoring(maturity_group='due',expected_publication_id=current['publication_id'],connection_factory=self.factory)
        self.assertEqual(unconfirmed['status'],'position_unconfirmed')
        self.assertIsNone(unconfirmed['summary']['contracts'])
        stale=get_monitoring(scope='all',maturity_group='overdue',expected_publication_id=p['publication_id'],connection_factory=self.factory)
        self.assertEqual(stale['status'],'stale_scope')
        with self.assertRaises(ValueError):get_monitoring(maturity_group='overdue',connection_factory=self.factory)
        admin,_,_=self.user(('admin',));state={};establish_session(state,read_principal(admin,connection_factory=self.factory))
        with self.assertRaises(AccessDenied):read_maturity(state,connection_factory=self.factory)

    def test_ui_drilldown_reset_and_legacy_summary_scope(self):
        from src.ui.executive.maturity import open_monitoring
        from src.database.maturity import get_maturity
        from src.ui.executive.portfolio_summary import open_monitoring as open_summary
        from src.database.active_kpis import get_active_kpis
        app=self.app();app.switch_page('pages/executive/maturity.py').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Jatuh Tempo Pembiayaan' in e.value for e in app.get('html')))
        result=get_maturity(marketing_id=self.stored['marketing'][0],sector_id=self.stored['sectors'][0],connection_factory=self.factory)
        state=app.session_state
        with patch('src.ui.executive.maturity.st.session_state',state),patch('src.ui.executive.monitoring.st.session_state',state),patch('src.ui.executive.maturity.st.switch_page'):
            open_monitoring(result,'overdue')
        self.assertEqual(state['monitor_scope'],'Semua Pembiayaan');self.assertEqual(state['monitor_maturity'],'overdue')
        app.switch_page('pages/executive/monitoring.py').run()
        self.assertFalse(app.exception)
        self.assertEqual(state['monitor_marketing'],self.stored['marketing'][0])
        self.assertTrue(any('Sudah lewat jatuh tempo' in e.value for e in app.caption))
        next(b for b in app.button if b.label=='Reset filter').click().run()
        self.assertIsNone(state['monitor_maturity']);self.assertIsNone(state['monitor_expected_publication'])
        # Ringkasan drilldowns explicitly clear the maturity predicate.
        summary=get_active_kpis(include_context=True,connection_factory=self.factory)
        from src.auth.session import SESSION_KEY
        saved={SESSION_KEY:state[SESSION_KEY], 'monitor_maturity':'overdue'}
        with patch('src.ui.executive.portfolio_summary.st.session_state',saved),patch('src.ui.executive.monitoring.st.session_state',saved),patch('src.ui.executive.portfolio_summary.st.switch_page'):
            open_summary(summary,'arrears')
        self.assertIsNone(saved['monitor_maturity']);self.assertEqual(saved['monitor_condition'],'arrears')
        saved['maturity_selected_group']='late_180'
        with patch('src.ui.executive.maturity.st.session_state',saved),patch('src.ui.executive.monitoring.st.session_state',saved),patch('src.ui.executive.maturity.st.switch_page'):
            open_monitoring(result,None)
        self.assertEqual(saved['monitor_maturity'],'late_180')

    def test_cross_filter_reset_and_dropdown_sync_helpers(self):
        from src.ui.executive.maturity import reset_maturity_selection, sync_from_dropdown
        fake_state = {
            'maturity_active_group': 'next60',
            'maturity_selected_group': 'next60',
            'maturity_chart_reset': 2,
            'maturity_chart_sync_token': 0,
        }
        with patch('src.ui.executive.maturity.st.session_state', fake_state):
            reset_maturity_selection()
        self.assertIsNone(fake_state['maturity_active_group'])
        self.assertEqual(fake_state['maturity_selected_group'], 'overdue')
        self.assertIsNone(fake_state['maturity_chart_sync_group'])
        self.assertEqual(fake_state['maturity_chart_reset'], 3)
        with patch('src.ui.executive.maturity.st.session_state', fake_state):
            fake_state['maturity_selected_group'] = 'late_90'
            sync_from_dropdown()
            self.assertEqual(fake_state['maturity_active_group'], 'overdue')
            self.assertEqual(fake_state['maturity_chart_sync_group'], 'overdue')
            self.assertEqual(fake_state['maturity_chart_sync_token'], 1)
            fake_state['maturity_selected_group'] = 'next30'
            sync_from_dropdown()
            self.assertEqual(fake_state['maturity_active_group'], 'next30')
            self.assertEqual(fake_state['maturity_chart_sync_group'], 'next30')
            self.assertEqual(fake_state['maturity_chart_sync_token'], 2)

    def test_no_publication_and_database_errors_do_not_show_zero_analysis(self):
        from src.database.maturity import get_maturity
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        empty=get_maturity(connection_factory=self.factory)
        self.assertEqual(empty['status'],'no_publication');self.assertIsNone(empty['coverage'])
        app=self.app();app.switch_page('pages/executive/maturity.py').run()
        self.assertFalse(app.exception);self.assertTrue(app.info)
        self.assertFalse(any('class="mt-chart-grid"' in e.value for e in app.get('html')))
        import pymysql
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_CONNECTION_DETAIL')):
            app=self.app();app.switch_page('pages/executive/maturity.py').run()
        self.assertTrue(app.error);self.assertNotIn('PRIVATE_CONNECTION_DETAIL',app.error[0].value)
