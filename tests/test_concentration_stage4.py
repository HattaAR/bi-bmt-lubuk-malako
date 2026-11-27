"""Independent boundary, coverage and drilldown contract checks for stage four."""
import unittest,os
from unittest.mock import patch
from decimal import Decimal as D
from src.services.concentration_groups import summarize, group_identity, sql_group_scope


def row(nominal='10000000',tenor='12',unit='B',out='100',arrears='10',sector=1,label='Sektor A'):
    return dict(original_principal=nominal,recorded_tenor=tenor,installment_unit_code=unit,
                outstanding_principal=out,overdue_principal=arrears,sector_id=sector,sector_name=label)


class GroupingTests(unittest.TestCase):
    def test_nominal_boundaries_and_unknown_are_exhaustive(self):
        values=['0','9999999.99','10000000','50000000','50000000.01',None,'-1','bad']
        result=summarize([row(nominal=v) for v in values])
        groups={g['key']:g for g in result['dimensions']['nominal']}
        self.assertEqual({k:g['contracts'] for k,g in groups.items()},dict(lt10=2,from10to50=2,gt50=1,unknown=3))
        for dimension in result['dimensions'].values():
            self.assertEqual(sum(g['contracts'] for g in dimension),8)
            self.assertEqual(sum(g['outstanding_principal'] for g in dimension),D('800'))
            self.assertEqual(sum(g['overdue_principal'] for g in dimension),D('80'))

    def test_tenor_is_not_converted_or_inferred_from_code(self):
        result=summarize([row(unit='B'),row(unit='M'),row(unit='X'),row(unit=None),row(tenor=None),row(tenor='0'),row(tenor='12.5')])
        groups=result['dimensions']['tenor']
        self.assertEqual(len(groups),6)
        self.assertEqual(sum(g['contracts'] for g in groups),7)
        labels=' '.join(g['label'] for g in groups)
        self.assertNotIn('bulan',labels);self.assertNotIn('minggu',labels)
        self.assertIn('12,5',labels)

    def test_contribution_is_not_group_ratio(self):
        result=summarize([row(out='100',arrears='20'),row(out='900',arrears='80',sector=2)])
        first=next(g for g in result['dimensions']['sector'] if g['key']=='1')
        self.assertEqual(first['outstanding_share_percent'],D('10'))
        self.assertEqual(first['arrears_contribution_percent'],D('20'))
        self.assertEqual(first['arrears_ratio_percent'],D('20'))
        second=next(g for g in result['dimensions']['sector'] if g['key']=='2')
        self.assertEqual(second['arrears_contribution_percent'],D('80'))
        self.assertEqual(second['arrears_ratio_percent'],D('80')/D('900')*100)

    def test_both_arrears_denominators_are_visible_in_each_tab(self):
        from src.ui.executive.concentration_analysis import charts_html

        result = dict(publication={'publication_id': 1}, filters={}, **summarize([
            row(nominal='1000000', tenor='6', out='100', arrears='20'),
            row(nominal='20000000', tenor='12', out='900', arrears='80', sector=2),
            row(nominal='60000000', tenor='18', out='0', arrears='0', sector=3),
        ]))
        for dimension in result['dimensions']:
            html = charts_html(result, dimension)
            self.assertIn('80,00% dari total tunggakan', html)
            self.assertIn('Rasio 8,89% terhadap sisa pokok kelompok', html)
            self.assertIn('Rasio tidak tersedia', html)

    def test_missing_invalid_money_is_not_zero(self):
        result=summarize([row(out=None,arrears='bad'),row(out='0',arrears='0')])
        self.assertIsNone(result['totals']['outstanding_principal'])
        self.assertIsNone(result['totals']['overdue_principal'])
        self.assertEqual(result['totals']['invalid_outstanding_records'],1)
        self.assertIsNone(result['dimensions']['sector'][0]['arrears_contribution_percent'])
        zero=summarize([row(out='0',arrears='0')])
        self.assertIsNone(zero['dimensions']['sector'][0]['arrears_ratio_percent'])
        self.assertIsNone(zero['dimensions']['sector'][0]['arrears_contribution_percent'])
        self.assertEqual(summarize([])['totals']['contracts'],0)

    def test_unknown_sector_and_safe_parameterized_scope(self):
        result=summarize([row(label=''),row(sector=2,label=None)])
        self.assertTrue(all('Tidak diketahui' in g['label'] for g in result['dimensions']['sector']))
        for dimension in ('sector','tenor','nominal'):
            for group in result['dimensions'][dimension]:
                clause,args=sql_group_scope(dimension,group['key'])
                self.assertNotIn(group['label'],clause)
                self.assertEqual(clause.count('%s'),len(args))
        for dimension,key in [('nominal','injection'),('sector','1 OR 1=1'),('tenor','["B", "12"]'),('marketing','1')]:
            with self.assertRaises(ValueError):sql_group_scope(dimension,key)

    def test_canonical_tenor_roundtrip(self):
        key,label=group_identity(row(tenor='12.500',unit=' B '),'tenor')
        self.assertEqual(key,'["B","12.5"]')
        clause,args=sql_group_scope('tenor',key)
        self.assertEqual(args,['B',D('12.5')])


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Synthetic database only')
class ConcentrationDatabaseTests(unittest.TestCase):
    from tests.test_monitoring import MonitoringTests as _Base
    setUpClass=classmethod(_Base.setUpClass.__func__)
    portfolio=_Base.portfolio
    user=_Base.user
    app=_Base.app

    def setUp(self):
        from tests.concentration_stage4_support import install_fixture
        self.stored=install_fixture(self)
        self.actor,_,_=self.user(('executive',))
        for target in ('src.auth.service.get_connection','src.auth.actions.get_connection'):
            p=patch(target,self.factory);p.start();self.addCleanup(p.stop)

    def read(self,**args):
        from src.database.concentration_analysis import get_concentration_analysis
        return get_concentration_analysis(connection_factory=self.factory,**args)

    def test_all_dimensions_reconcile_with_monitoring_before_pagination(self):
        from src.database.monitoring import get_monitoring
        r=self.read()
        self.assertEqual(r['totals']['contracts'],15)
        self.assertEqual(r['totals']['outstanding_principal'],D('5000'))
        self.assertEqual(r['totals']['overdue_principal'],D('450'))
        self.assertIsNone(r['publication']['position_date'])
        for dimension,groups in r['dimensions'].items():
            self.assertEqual(sum(g['contracts'] for g in groups),15)
            self.assertEqual(sum(g['outstanding_principal'] for g in groups),D('5000'))
            codes=[]
            for g in groups:
                args=dict(scope='all',concentration_dimension=dimension,concentration_group=g['key'],expected_publication_id=r['publication']['publication_id'],page_size=5,connection_factory=self.factory)
                linked=get_monitoring(**args)
                self.assertEqual(linked['summary']['contracts'],g['contracts'])
                self.assertEqual(linked['summary']['outstanding_principal'],g['outstanding_principal'])
                self.assertEqual(linked['summary']['overdue_principal'],g['overdue_principal'])
                if dimension=='sector' and g['label']=='Tidak diketahui':self.assertIn('Tidak diketahui',linked['concentration_scope']['label'])
                for page in range(1,linked['pages']+1):codes.extend(x['financing_code'] for x in get_monitoring(**args,page=page)['rows'])
            self.assertEqual(len(codes),15);self.assertEqual(len(set(codes)),15)

    def test_filters_are_preserved_and_stale_scope_guarded(self):
        from src.database.monitoring import get_monitoring
        from src.auth.actions import read_concentration_analysis
        from src.auth.session import establish_session,AccessDenied
        from src.auth.service import read_principal
        args=dict(marketing_id=self.stored['marketing'][0],sector_id=self.stored['sectors'][0])
        r=self.read(**args)
        self.assertEqual(r['totals']['contracts'],9)
        for dimension,groups in r['dimensions'].items():
            for g in groups:
                linked=get_monitoring(**args,scope='all',concentration_dimension=dimension,concentration_group=g['key'],expected_publication_id=r['publication']['publication_id'],connection_factory=self.factory)
                self.assertEqual(linked['summary']['contracts'],g['contracts'])
        self.portfolio()
        stale=get_monitoring(scope='all',concentration_dimension='nominal',concentration_group='lt10',expected_publication_id=r['publication']['publication_id'],connection_factory=self.factory)
        self.assertEqual(stale['status'],'stale_scope');self.assertFalse(stale['rows'])
        with self.assertRaises(ValueError):get_monitoring(concentration_dimension='nominal',concentration_group='lt10',connection_factory=self.factory)
        admin,_,_=self.user(('admin',));state={};establish_session(state,read_principal(admin,connection_factory=self.factory))
        with self.assertRaises(AccessDenied):read_concentration_analysis(state,connection_factory=self.factory)

    def test_pointer_read_once_snapshot_and_legacy_marketing_unaffected(self):
        from src.database.active_portfolio import current_active_publication
        from src.database.concentration import get_concentration
        p=self.read()['publication']
        def change(q):
            old=current_active_publication(q);self.portfolio();return old
        with patch('src.database.concentration_analysis.current_active_publication',side_effect=change) as pointer:
            r=self.read()
        self.assertEqual(pointer.call_count,1)
        self.assertEqual(r['publication']['publication_id'],p['publication_id'])
        self.assertEqual(r['totals']['contracts'],15)
        marketing=get_concentration(group_by='marketing',connection_factory=self.factory)
        self.assertEqual(marketing['totals']['active_contracts'],4)

    def test_ui_latest_group_reset_unknown_and_legacy_drilldowns(self):
        from src.ui.executive.concentration_analysis import open_monitoring
        from src.ui.executive.monitoring import reset_monitor
        from src.ui.executive.maturity import open_monitoring as open_maturity
        from src.ui.executive.portfolio_summary import open_monitoring as open_summary
        from src.database.active_kpis import get_active_kpis
        r=self.read();app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('ca-charts' in e.value for e in app.get('html')))
        self.assertTrue(any('Tanggal posisi belum dikonfirmasi' in e.value for e in app.get('html')))
        from src.auth.session import SESSION_KEY
        # Exercise the callback with valid native state; do not mutate a sector
        # selectbox into a nominal value (AppTest serializes that old widget).
        state={SESSION_KEY:app.session_state[SESSION_KEY],'concentration_selected_group':'from10to50'}
        with patch('src.ui.executive.concentration_analysis.st.session_state',state),patch('src.ui.executive.monitoring.st.session_state',state),patch('src.ui.executive.concentration_analysis.st.switch_page'):
            open_monitoring(r,'nominal')
        self.assertEqual(state['monitor_concentration'],dict(dimension='nominal',key='from10to50'))
        self.assertEqual(state['monitor_scope'],'Semua Pembiayaan')
        app=self.app()
        for key,value in state.items():app.session_state[key]=value
        app.switch_page('pages/executive/monitoring.py').run();self.assertFalse(app.exception)
        self.assertTrue(any('Filter Konsentrasi aktif' in e.value for e in app.caption))
        next(b for b in app.button if b.label=='Reset filter').click().run()
        self.assertIsNone(app.session_state['monitor_concentration']);self.assertIsNone(app.session_state['monitor_expected_publication'])
        summary=get_active_kpis(include_context=True,connection_factory=self.factory)
        with patch('src.ui.executive.portfolio_summary.st.session_state',state),patch('src.ui.executive.monitoring.st.session_state',state),patch('src.ui.executive.portfolio_summary.st.switch_page'):
            state['monitor_concentration']=dict(dimension='nominal',key='lt10');open_summary(summary,'arrears')
        self.assertIsNone(state['monitor_concentration']);self.assertEqual(state['monitor_condition'],'arrears')

    def test_empty_zero_missing_publication_and_safe_failure(self):
        self.assertEqual(self.read(marketing_id=9999999)['status'],'empty_selection')
        self.portfolio([('L','0','0','0',0,0)])
        r=self.read();g=r['dimensions']['nominal'][0]
        self.assertIsNone(g['outstanding_share_percent']);self.assertIsNone(g['arrears_contribution_percent']);self.assertIsNone(g['arrears_ratio_percent'])
        from src.ui.executive.concentration_analysis import charts_html
        self.assertIn('Tidak ada tunggakan pokok tercatat',charts_html(r,'nominal'))
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        self.assertEqual(self.read()['status'],'no_publication')
        app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertFalse(app.exception);self.assertTrue(app.info)
        import pymysql
        with patch('src.auth.actions.get_connection',side_effect=pymysql.OperationalError(2003,'PRIVATE_CONNECTION_DETAIL')):
            app=self.app();app.switch_page('pages/executive/concentration.py').run()
        self.assertTrue(app.error);self.assertNotIn('PRIVATE_CONNECTION_DETAIL',app.error[0].value)

    def test_group_picker_updates_when_filter_removes_selected_group(self):
        app=self.app();app.switch_page('pages/executive/concentration.py').run()
        original=app.selectbox(key='concentration_selected_group').value
        app.selectbox(key='executive_sector').select(self.stored['sectors'][1]).run()
        self.assertFalse(app.exception)
        selected=app.selectbox(key='concentration_selected_group').value
        self.assertNotEqual(selected,original)
        self.assertEqual(selected,str(self.stored['sectors'][1]))
        self.assertEqual(app.session_state['concentration_selected_group'],selected)

