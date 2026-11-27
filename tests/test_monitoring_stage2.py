"""Stage-two contracts. All DB writes use newly created synthetic schemas."""
from datetime import date
from decimal import Decimal
import os
import unittest
from unittest.mock import patch
from tests.test_active_candidate import CandidateFixture,active_row


class InstallmentParsingTests(CandidateFixture):
    def test_source_installment_positive_zero_and_missing_are_distinct(self):
        for raw,expected in (('15.25',Decimal('15.25')),('0',Decimal(0)),(None,None)):
            row=active_row(angsuran_pokok=raw)
            if raw is None:row.pop('angsuran_pokok')
            candidate=self.prepare([(2,row)])
            self.assertEqual(candidate.rows[0].source_installment_principal,expected)

    def test_bad_optional_installment_warns_without_changing_model_or_totals(self):
        for raw in ('-1','NaN','1.001',''):
            candidate=self.prepare([(2,active_row(angsuran_pokok=raw))])
            self.assertIsNone(candidate.rows[0].source_installment_principal)
            self.assertTrue(any(f.rule_code=='INSTALLMENT_PRINCIPAL_INVALID' and f.severity=='warning' for f in candidate.findings))
            self.assertEqual(candidate.rows[0].model_input_status,'not_checked')
            self.assertEqual(candidate.summary['totals']['saldo_nominatif'],Decimal('80.05'))


class OperationalSimulationTests(unittest.TestCase):
    def test_explicit_period_and_context_signature(self):
        from src.ui.executive.detail_simulation import signature
        row=dict(financing_code='PB-000001-000002',outstanding_principal=Decimal('100.01'))
        p=dict(publication_id=1,dataset_version_id=1)
        first=signature(p,row,3,date(2024,1,31),'monthly')
        self.assertNotEqual(first,signature(dict(p,publication_id=2),row,3,date(2024,1,31),'monthly'))
        self.assertNotEqual(first,signature(p,dict(row,financing_code='PB-000001-000003'),3,date(2024,1,31),'monthly'))
        self.assertNotEqual(first,signature(p,row,3,date(2024,1,31),None))

    def test_ui_does_not_invoke_model(self):
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'src/ui/executive/monitoring.py').read_text(encoding='utf-8')
        self.assertNotIn('render_model_analysis',text)
        self.assertNotIn('model_analysis import',text)

    def test_research_description_does_not_claim_operational_score(self):
        from src.ui.executive.methodology import metadata_html
        from src.services.methodology import public_documentation
        html=metadata_html(dict(status='verified',scoring_enabled=True))
        self.assertIn('tidak ditampilkan pada detail operasional',html)
        self.assertNotIn('aktif hanya pada detail',html)
        self.assertIn('tidak menampilkan atau memanggil skor model',public_documentation())


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated synthetic DB only')
class InstallmentDatabaseTests(CandidateFixture):
    @classmethod
    def setUpClass(cls):
        from tests.test_active_kpis import ActiveKPIMySQLTests
        ActiveKPIMySQLTests.setUpClass.__func__(cls)

    def test_schema_and_candidate_are_idempotent_and_reconcile(self):
        from src.database.installment_schema import apply_installment_schema
        from src.database.active_candidates import store_candidate,assert_dataset_mutable,CandidateLoadError
        with self.factory() as c:
            self.assertTrue(apply_installment_schema(c));self.assertFalse(apply_installment_schema(c))
            candidate=self.prepare([(2,active_row(angsuran_pokok='15.25')),(3,active_row('0000456',angsuran_pokok='0'))])
            with c.cursor() as q:
                first=store_candidate(q,candidate);second=store_candidate(q,candidate)
                self.assertTrue(second.reused);self.assertEqual(first.dataset_version_id,second.dataset_version_id)
                q.execute('SELECT source_installment_principal FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY source_row_number',(first.dataset_version_id,))
                self.assertEqual([r['source_installment_principal'] for r in q.fetchall()],[Decimal('15.25'),Decimal(0)])
                self.assertEqual(first.reconciliation['totals']['saldo_nominatif'],Decimal('160.10'))
                q.execute("UPDATE dataset_versions SET status='published' WHERE dataset_version_id=%s",(first.dataset_version_id,))
                with self.assertRaises(CandidateLoadError):assert_dataset_mutable(q,first.dataset_version_id)
            c.rollback()
        with self.factory() as c:
            with c.cursor() as q:
                q.execute('SELECT COUNT(*) AS n FROM fact_pembiayaan_aktif')
                self.assertEqual(q.fetchone()['n'],0)



@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated synthetic DB only')
class MonitoringStage2Tests(unittest.TestCase):
    from tests.test_monitoring import MonitoringTests as _Base
    setUpClass=classmethod(_Base.setUpClass.__func__)
    setUp=_Base.setUp
    portfolio=_Base.portfolio
    user=_Base.user
    app=_Base.app
    read=_Base.read

    def test_old_schema_detail_stays_available_without_reading_excel(self):
        code=self.read(scope='all')['rows'][0]['financing_code']
        with patch('src.etl.validate_active.read_xls',side_effect=AssertionError('UI may not read Excel')):
            detail=self.read(detail_code=code)['detail']
        self.assertIsNone(detail['source_installment_principal'])
        self.assertFalse(detail['installment_storage_available'])

    def test_scoped_simulation_live_guards_and_publication_checks(self):
        from src.auth.actions import simulate_monitoring_principal
        from src.auth.service import read_principal
        from src.auth.session import establish_session,AccessDenied
        result=self.read();code=result['rows'][0]['financing_code'];state={}
        establish_session(state,read_principal(self.actor,connection_factory=self.factory))
        args=dict(detail_code=code,expected_publication_id=result['publication']['publication_id'],
            months=3,start_date=date(2024,1,31),period_unit='monthly',connection_factory=self.factory)
        outcome=simulate_monitoring_principal(state,**args)
        self.assertEqual(sum(r['principal'] for r in outcome['result']['schedule']),result['rows'][0]['outstanding_principal'])
        self.assertEqual(outcome['result']['schedule'][-1]['balance'],0)
        self.assertEqual(outcome['result']['schedule'][1]['date'],date(2024,2,29))
        with self.assertRaises(ValueError):simulate_monitoring_principal(state,**dict(args,period_unit=None))
        self.portfolio([('L','100','50','1',0,0)])
        self.assertEqual(simulate_monitoring_principal(state,**args)['status'],'stale_version')
        admin,_,_=self.user(('admin',));establish_session(state,read_principal(admin,connection_factory=self.factory))
        with self.assertRaises(AccessDenied):simulate_monitoring_principal(state,**args)

    def test_access_revoked_during_calculation_cannot_return_result(self):
        from src.auth.actions import simulate_monitoring_principal
        from src.auth.service import read_principal
        from src.auth.session import establish_session,AuthenticationRequired,SESSION_KEY
        from src.services.simulation import simulate_principal
        data=self.read();state={}
        establish_session(state,read_principal(self.actor,connection_factory=self.factory))
        def revoke(*args,**kwargs):
            result=simulate_principal(*args,**kwargs)
            with self.factory() as c:
                with c.cursor() as q:q.execute("DELETE FROM app_user_roles WHERE user_id=%s AND role_code='executive'",(self.actor,))
                c.commit()
            return result
        with patch('src.services.simulation.simulate_principal',side_effect=revoke):
            with self.assertRaises(AuthenticationRequired):
                simulate_monitoring_principal(state,detail_code=data['rows'][0]['financing_code'],
                    expected_publication_id=data['publication']['publication_id'],months=3,
                    start_date=date(2024,1,31),period_unit='monthly',connection_factory=self.factory)
        self.assertNotIn('monitor_sim_result',state)
        self.assertNotIn(SESSION_KEY,state)

    def test_detail_calculate_invalidate_close_and_no_model_call(self):
        from src.auth.session import SESSION_KEY
        app=self.app();app.switch_page('pages/executive/monitoring.py').run()
        data=self.read();code=data['rows'][0]['financing_code']
        app.session_state['monitor_detail']=code
        app.session_state['monitor_sim_expander']=True
        with patch('src.auth.actions.analyze_monitoring_model',side_effect=AssertionError('Operational detail must not infer')) as inference:
            app.run();self.assertFalse(app.exception)
            app.selectbox(key='monitor_sim_unit').select('monthly').run()
            app.number_input(key='monitor_sim_months').set_value(3).run()
            app.date_input(key='monitor_sim_start').set_value(date(2024,1,31)).run()
            app.button(key='monitor_sim_calculate').click().run()
            self.assertFalse(app.exception)
            self.assertIsNotNone(app.session_state['monitor_sim_result'])
            app.number_input(key='monitor_sim_months').set_value(4).run()
            self.assertIsNone(app.session_state['monitor_sim_result'])
            app.button(key='monitor_sim_calculate').click().run()
            self.assertIsNotNone(app.session_state['monitor_sim_result'])
            before=(app.session_state['monitor_page'],app.session_state['monitor_sort'])
            next(b for b in app.button if b.label=='Kembali ke daftar').click().run()
            self.assertIsNone(app.session_state['monitor_sim_result'])
            self.assertEqual(before,(app.session_state['monitor_page'],app.session_state['monitor_sort']))
            inference.assert_not_called()
        next(b for b in app.button if b.label=='Keluar').click().run()
        self.assertNotIn(SESSION_KEY,app.session_state)

    def test_old_simulation_url_selects_contract_in_monitoring(self):
        app=self.app();app.switch_page('pages/executive/simulation.py').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Pemantauan Pembiayaan' in x.value for x in app.get('html')))
        self.assertIsNone(app.session_state['monitor_detail'])
        self.assertFalse(any(link.label=='Simulasi Jadwal' for link in app.get('page_link')))


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated synthetic DB only')
class InstallmentLegacyDatabaseTests(CandidateFixture):
    setUpClass=classmethod(InstallmentDatabaseTests.setUpClass.__func__)

    def test_old_schema_records_optional_storage_warning(self):
        from src.database.active_candidates import store_candidate
        candidate=self.prepare([(2,active_row(angsuran_pokok='15.25'))])
        with self.factory() as c:
            with c.cursor() as q:
                result=store_candidate(q,candidate)
                q.execute("SELECT severity FROM validation_findings WHERE dataset_version_id=%s AND rule_code='INSTALLMENT_STORAGE_UNAVAILABLE'",(result.dataset_version_id,))
                self.assertEqual(q.fetchone(),dict(severity='warning'))
                self.assertTrue(store_candidate(q,candidate).reused)
            c.rollback()


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated synthetic DB only')
class ExtendedInstallmentReaderTests(unittest.TestCase):
    # Schema extension tests own another database, so legacy-reader checks do
    # not depend on unittest method ordering or on DDL committed by this test.
    _Base=MonitoringStage2Tests._Base
    setUpClass=classmethod(_Base.setUpClass.__func__)
    setUp=_Base.setUp
    portfolio=_Base.portfolio
    user=_Base.user
    read=_Base.read

    def test_extended_reader_preserves_source_zero_null_and_period_codes(self):
        from src.database.installment_schema import apply_installment_schema
        rows=self.read(scope='all')['rows'][:3]
        with self.factory() as c:
            apply_installment_schema(c)
            with c.cursor() as q:
                for row,amount,unit in zip(rows,(Decimal('15.25'),Decimal(0),None),('B','M','X')):
                    q.execute('UPDATE fact_pembiayaan_aktif SET source_installment_principal=%s,installment_unit_code=%s WHERE active_fact_id=%s',
                              (amount,unit,int(row['financing_code'].rsplit('-',1)[1])))
            c.commit()
        for row,amount,unit in zip(rows,(Decimal('15.25'),Decimal(0),None),('B','M','X')):
            detail=self.read(detail_code=row['financing_code'])['detail']
            self.assertEqual(detail['source_installment_principal'],amount)
            self.assertEqual(detail['installment_unit_code'],unit)
            self.assertTrue(detail['installment_storage_available'])



if __name__=='__main__':unittest.main()
