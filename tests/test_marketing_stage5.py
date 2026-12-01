"""Independent expectations for review workload, ratios and version-bound scope."""
import unittest,os
from decimal import Decimal as D
from unittest.mock import patch

def row(i,marketing=1,label='Fiktif',out='100',arrears='0',code='L'):
    return dict(active_fact_id=i,marketing_id=marketing,marketing_name=label,marketing_code=str(marketing),
        mapping_status='mapped',outstanding_principal=out,overdue_principal=arrears,collectibility_code=code)

class MarketingGroupingTests(unittest.TestCase):
    def test_union_not_sum_and_ratios_use_each_portfolio(self):
        from src.services.marketing_groups import summarize
        r=summarize([row(1,arrears='10'),row(2,code='KL',arrears='20'),row(3,code='M'),row(4,marketing=2,out='50',arrears='25')])
        a,b=r['groups']
        self.assertEqual((a['contracts'],a['contracts_with_arrears'],a['npf_contracts'],a['review_contracts']),(3,2,2,3))
        self.assertEqual(a['arrears_ratio_percent'],D(10))
        self.assertEqual(b['arrears_ratio_percent'],D(50))
        self.assertEqual(r['totals']['review_contracts'],4)
        self.assertEqual(r['totals']['overdue_principal'],D(55))
        self.assertEqual(sum(g['outstanding_principal'] for g in r['groups']),D(350))

    def test_same_empty_unmapped_labels_keep_identity_and_records(self):
        from src.services.marketing_groups import summarize
        rows=[row(1),row(2,marketing=2),row(3,marketing=3,label=''),row(4,marketing=4,label=None,code='OTHER')]
        rows[-1]['mapping_status']='unmapped'
        r=summarize(rows)
        self.assertEqual(len(r['groups']),4)
        self.assertEqual(len({g['label'] for g in r['groups']}),4)
        self.assertEqual(sum(g['contracts'] for g in r['groups']),4)
        self.assertIn('Marketing tidak diketahui',' '.join(g['label'] for g in r['groups']))
        self.assertEqual(r['totals']['composition']['UNKNOWN'],1)

    def test_zero_invalid_and_unknown_are_not_fabricated_zero(self):
        from src.services.marketing_groups import summarize
        zero=summarize([row(1,out='0')])['groups'][0]
        self.assertIsNone(zero['arrears_ratio_percent']);self.assertEqual(zero['ratio_reason'],'zero_outstanding')
        for value in (None,'bad','NaN','Infinity','-1'):
            r=summarize([row(1,arrears=value),row(2,code='D',arrears=value)])
            self.assertIsNone(r['totals']['overdue_principal'])
            self.assertIsNone(r['totals']['review_contracts'])
            self.assertEqual(r['totals']['known_review_contracts'],1)
            self.assertEqual(r['totals']['unknown_review_records'],1)
            self.assertEqual(r['totals']['invalid_arrears_records'],2)
            self.assertIsNone(r['groups'][0]['arrears_ratio_percent'])
        self.assertEqual(summarize([])['groups'],[])

    def test_duplicate_fact_identity_is_rejected_not_double_counted(self):
        from src.services.marketing_groups import summarize
        with self.assertRaises(ValueError):summarize([row(1),row(1)])

@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated synthetic DB required')
class MarketingDatabaseTests(unittest.TestCase):
    from tests.test_marketing_portfolio import MarketingPortfolioTests as _Base
    setUpClass=classmethod(_Base.setUpClass.__func__)
    portfolio=_Base.portfolio;user=_Base.user;app=_Base.app

    def setUp(self):
        from tests.marketing_stage5_support import install_fixture
        self.stored=install_fixture(self);self.actor,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self,**filters):
        from src.database.marketing_analysis import get_marketing_analysis
        return get_marketing_analysis(connection_factory=self.factory,**filters)

    def test_totals_all_review_and_pagination_match_independent_fixture(self):
        from src.database.monitoring import get_monitoring
        r=self.read();self.assertEqual((r['totals']['contracts'],r['totals']['review_contracts']),(20,8))
        self.assertEqual((r['totals']['outstanding_principal'],r['totals']['overdue_principal']),(D(13500),D(695)))
        expected=((13,4,13000,600),(4,3,300,75),(2,1,200,20),(1,0,0,0))
        groups={g['id']:g for g in r['groups']}
        for identifier,(count,review,out,arrears) in zip(self.stored['marketing'],expected):
            g=groups[identifier];self.assertEqual((g['contracts'],g['review_contracts'],g['outstanding_principal'],g['overdue_principal']),(count,review,D(out),D(arrears)))
            for scope,n in (('all',count),('review',review)):
                args=dict(marketing_id=identifier,scope=scope,page_size=5,expected_publication_id=r['publication']['publication_id'],connection_factory=self.factory)
                linked=get_monitoring(**args);self.assertEqual(linked['summary']['contracts'],n)
                codes=[row['financing_code'] for p in range(1,linked['pages']+1) for row in get_monitoring(**args,page=p)['rows']]
                self.assertEqual(len(set(codes)),n)
                if scope=='all':
                    self.assertEqual(linked['summary']['outstanding_principal'],g['outstanding_principal'])
                    self.assertEqual(linked['summary']['overdue_principal'],g['overdue_principal'])

    def test_filters_snapshot_once_stale_and_legacy_concentration(self):
        from src.database.active_portfolio import current_active_publication
        from src.database.monitoring import get_monitoring
        from src.database.concentration import get_concentration
        from src.database.concentration_analysis import get_concentration_analysis
        r=self.read(marketing_id=self.stored['marketing'][0],sector_id=self.stored['sectors'][1])
        self.assertEqual(r['totals']['contracts'],2)
        self.assertEqual(r['totals']['review_contracts'],1)
        self.assertEqual(self.read(marketing_id=18446744073709551615)['status'],'empty_selection')
        legacy=get_concentration(group_by='marketing',connection_factory=self.factory)
        concentration=get_concentration_analysis(connection_factory=self.factory)
        self.assertEqual(legacy['totals']['outstanding_principal'],D(13500))
        self.assertEqual(concentration['totals']['overdue_principal'],D(695))
        def changed(q):
            p=current_active_publication(q);self.portfolio();return p
        with patch('src.database.marketing_analysis.current_active_publication',side_effect=changed) as pointer:
            pinned=self.read()
        self.assertEqual(pointer.call_count,1);self.assertEqual(pinned['totals']['contracts'],20)
        stale=get_monitoring(scope='review',marketing_id=r['groups'][0]['id'],expected_publication_id=r['publication']['publication_id'],connection_factory=self.factory)
        self.assertEqual(stale['status'],'stale_scope');self.assertFalse(stale['rows'])

    def test_guard_revocation_and_no_publication(self):
        from src.auth.actions import read_marketing_analysis
        from src.auth.session import establish_session,AccessDenied,AuthenticationRequired,SESSION_KEY
        from src.auth.service import read_principal
        admin,_,_=self.user(('admin',));state={};establish_session(state,read_principal(admin,connection_factory=self.factory))
        with self.assertRaises(AccessDenied):read_marketing_analysis(state,connection_factory=self.factory)
        establish_session(state,read_principal(self.actor,connection_factory=self.factory))
        from src.database.marketing_analysis import get_marketing_analysis
        def revoke(**kwargs):
            data=get_marketing_analysis(**kwargs)
            with self.factory() as c:
                with c.cursor() as q:q.execute('DELETE FROM app_user_roles WHERE user_id=%s',(self.actor,))
                c.commit()
            return data
        with patch('src.database.marketing_analysis.get_marketing_analysis',side_effect=revoke):
            with self.assertRaises(AuthenticationRequired):read_marketing_analysis(state,connection_factory=self.factory)
        self.assertNotIn(SESSION_KEY,state)
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        empty=self.read();self.assertEqual(empty['status'],'no_publication');self.assertIsNone(empty['totals']['contracts'])

    def test_native_selected_state_callbacks_reset_and_account_isolation(self):
        from src.ui.executive.layout import MARKETING_FILTERS, MONITOR_FILTERS
        from src.auth.session import SESSION_KEY
        app=self.app();app.switch_page('pages/executive/marketing.py').run();self.assertFalse(app.exception)
        self.assertNotIn('marketing_composition_metric',app.session_state)
        a,b,empty,zero=self.stored['marketing']
        app.selectbox(key='marketing_selected').select(b).run()
        with patch('src.ui.executive.marketing.st.switch_page') as navigate:
            app.button(key='marketing_open_review').click().run()
            from src.ui.shared.paths import ROOT
            navigate.assert_called_once_with(ROOT/'pages/executive/monitoring.py')
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state[MONITOR_FILTERS[0]],b)
        self.assertEqual(app.session_state['monitor_scope'],'Perlu Ditinjau')
        self.assertEqual(app.session_state['monitor_expected_publication'],self.stored['publication'])
        next(x for x in app.button if x.label=='Reset filter').click().run()
        self.assertIsNone(app.session_state[MARKETING_FILTERS[0]])
        self.assertEqual(app.session_state[MONITOR_FILTERS[0]],b)
        source_sector=self.stored['sectors'][0]
        app.selectbox(key=MARKETING_FILTERS[1]).select(source_sector).run()
        with patch('src.ui.executive.marketing.st.switch_page') as navigate:
            app.button(key=f'marketing_open_quality_{a}').click().run()
            navigate.assert_called_once_with(ROOT/'pages/executive/monitoring.py')
        self.assertEqual(app.session_state['monitor_scope'],'Semua Pembiayaan')
        self.assertEqual(app.session_state[MONITOR_FILTERS[0]],a)
        self.assertEqual(app.session_state[MONITOR_FILTERS[1]],source_sector)
        self.assertEqual(app.session_state[MARKETING_FILTERS[1]],source_sector)
        self.assertEqual(app.session_state['monitor_expected_publication'],self.stored['publication'])
        next(x for x in app.button if x.label=='Reset filter').click().run()
        app.selectbox(key='marketing_selected').select(empty).run()
        app.selectbox(key=MARKETING_FILTERS[0]).select(a).run()
        self.assertEqual(app.session_state['marketing_selected'],a)
        with patch('src.ui.executive.marketing.st.switch_page') as navigate:
            app.button(key='marketing_open_review').click().run()
            navigate.assert_called_once_with(ROOT/'pages/executive/monitoring.py')
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['monitor_scope'],'Perlu Ditinjau')
        next(x for x in app.button if x.label=='Keluar').click().run()
        self.assertNotIn(SESSION_KEY,app.session_state)
        self.assertNotIn('marketing_selected',app.session_state)

class MarketingPresentationTests(unittest.TestCase):
    def test_workload_ranking_preserves_denominator_in_review_tooltip(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import workload_html
        r=dict(publication=dict(publication_id=1),filters={},**summarize([row(1,arrears='10'),row(2,code='KL',arrears='20')]))
        html=workload_html(r)
        self.assertEqual(html.count('<table'),1)
        self.assertIn('mk-workload-ranking',html)
        self.assertEqual(html.count('<tr data-marketing='),1)
        self.assertIn('mk-workload-value mk-workload-max">2</span>', html)
        self.assertNotIn('NPF Gabungan',html)
        self.assertIn('2 dari 2 kontrak perlu ditinjau (100,00%)',html)
        self.assertIn('data-marketing="1"',html)

    def test_missing_ratio_is_dash_and_source_html_escaped(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import quality_card_html
        r=dict(publication={},filters={},**summarize([row(1,label='<script>private</script>',out='0')]))
        html=quality_card_html(r['groups'][0])
        self.assertNotIn('<script>',html);self.assertIn('&lt;script&gt;',html)
        self.assertIn('Sisa pokok nol',html);self.assertIn('T/A',html)

    def test_invalid_amounts_and_unknown_review_are_visible_without_fake_zero(self):
        from src.services.marketing_groups import summarize
        from src.ui.executive.marketing import quality_card_html,workload_html
        r=dict(publication={},filters={},**summarize([row(1,out=None,arrears='bad')]))
        html=quality_card_html(r['groups'][0])+workload_html(r)
        self.assertIn('belum dapat dipastikan',html)
        self.assertIn('sisa pokok tidak valid atau kosong',html)
        self.assertIn('<strong>T/A</strong><span>NPF (KL/D/M)</span>',html)
        self.assertIn('<dt>Kontrak KL/D/M</dt><dd>0 kontrak (0,00%)</dd>',html)
        self.assertNotIn('mk-workload-fill',html)
        self.assertEqual(html.count('mk-workload-value">—</span>'),2)
