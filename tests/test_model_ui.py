"""Guard/mapping/freshness tests; synthetic records and optional test database."""
import importlib
import os
import unittest
from unittest.mock import patch
from datetime import date
from decimal import Decimal

try:
    policy=importlib.import_module('src.services.model_ui')
except ModuleNotFoundError:
    policy=None


class ModelUIContracts(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(policy,'Model UI bridge not implemented')

    def test_default_disabled_and_explicit_database_required(self):
        with patch.dict(os.environ,{},clear=True):self.assertFalse(policy.enabled())
        with patch.dict(os.environ,{'BI_BMT_MODEL_UI_ENABLED':'1','DB_NAME':'bi_bmt_test_synthetic'},clear=True):
            self.assertFalse(policy.enabled())
            os.environ['BI_BMT_MODEL_UI_DATABASE']='bi_bmt_test_synthetic'
            self.assertTrue(policy.enabled())
            os.environ['BI_BMT_MODEL_UI_DATABASE']='another_database'
            self.assertFalse(policy.enabled())

    def test_verified_metrics_only_in_data_uji(self):
        from src.services.methodology import inspect_evidence,evaluation_rows
        evidence=inspect_evidence()
        self.assertEqual(evidence['status'],'verified')
        rows=evaluation_rows(evidence,'Data Uji')
        lightgbm=next(r for r in rows if r['algorithm']=='LightGBM')
        self.assertAlmostEqual(lightgbm['accuracy'],0.6212938005390836)
        self.assertEqual(evidence['evaluation']['confusion_matrix'],[[227,230],[51,234]])
        for r in rows:
            if r['algorithm']!='LightGBM':self.assertIsNone(r['f1'])
        self.assertTrue(all(r['f1'] is None for r in evaluation_rows(evidence,'OOF Training')))

    def test_guard_precedes_data_and_model(self):
        from src.auth.actions import analyze_monitoring_model
        from src.auth.session import AccessDenied
        with patch('src.auth.actions.require_role',side_effect=AccessDenied),patch('src.database.model_input.read_model_record') as reader:
            with self.assertRaises(AccessDenied):analyze_monitoring_model({},detail_code='PB-009001-000001',expected_publication_id=1)
            reader.assert_not_called()

    def test_publication_changes_discard_result(self):
        from src.auth.actions import analyze_monitoring_model
        from src.services.model_inference import InferenceRecord
        record=InferenceRecord(1,9001,dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_margin=1.25,
            tgl_realisasi=date(2024,1,31),tgl_jatuh_tempo=date(2025,1,31)))
        with patch('src.auth.actions.require_role'),patch.object(policy,'enabled',return_value=True),\
             patch('src.database.model_input.read_model_record',side_effect=[record,None]):
            result=analyze_monitoring_model({},detail_code='PB-009001-000001',expected_publication_id=1)
        self.assertEqual(result['status'],'stale_version');self.assertIsNone(result['model'])

    def test_revocation_during_inference_never_returns_score(self):
        from src.auth.actions import analyze_monitoring_model
        from src.auth.session import AccessDenied
        from src.services.model_inference import InferenceRecord
        record=InferenceRecord(1,9001,dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_margin=1.25,
            tgl_realisasi=date(2024,1,31),tgl_jatuh_tempo=date(2025,1,31)))
        with patch('src.auth.actions.require_role',side_effect=[None,None,AccessDenied]),\
             patch.object(policy,'enabled',return_value=True),patch('src.database.model_input.read_model_record',return_value=record):
            with self.assertRaises(AccessDenied):
                analyze_monitoring_model({},detail_code='PB-009001-000001',expected_publication_id=1)

    def test_disabled_never_reads_or_loads_model(self):
        from src.auth.actions import analyze_monitoring_model
        with patch('src.auth.actions.require_role'),patch.object(policy,'enabled',return_value=False),\
             patch('src.database.model_input.read_model_record') as reader,patch.object(policy,'engine') as engine:
            self.assertEqual(analyze_monitoring_model({},detail_code='ignored',expected_publication_id=1)['status'],'disabled')
            reader.assert_not_called();engine.assert_not_called()


@unittest.skipUnless(os.getenv('BI_BMT_MODEL_UI_DB_TESTS')=='1','Explicit synthetic database only')
class ModelUIDatabaseTests(unittest.TestCase):
    def setUp(self):
        import json
        from pathlib import Path
        from src.auth.service import authenticate
        from src.auth.session import establish_session
        root=Path(__file__).resolve().parents[1]
        self.cfg=json.loads((root/'docs/screenshots/model-ui/fixture.json').read_text())
        private=json.loads((root/'tests/.model-ui-secret.json').read_text())
        from tests.mysql_support import test_database_name,get_test_connection
        name=test_database_name(self.cfg['database'])
        self.environment=patch.dict(os.environ,{'DB_NAME':name,'BI_BMT_MODEL_UI_DATABASE':name,'BI_BMT_MODEL_UI_ENABLED':'1'})
        self.environment.start();self.addCleanup(self.environment.stop)
        self.factory=lambda:get_test_connection(database=name)
        self.state={};establish_session(self.state,authenticate(private['username'],private['password']))

    def code(self,index):
        from src.database.active_review import financing_code
        return financing_code(self.cfg['dataset'],self.cfg['facts'][index])

    def test_source_mapping_and_result_identity(self):
        from src.database.model_input import read_model_record
        from src.auth.actions import analyze_monitoring_model
        args=dict(detail_code=self.code(0),expected_publication_id=self.cfg['publication'],connection_factory=self.factory)
        record=read_model_record(**args)
        self.assertEqual(record.values['jml_pinjaman'],Decimal('12000000'))
        self.assertEqual(record.values['bi_margin'],Decimal('1.25'))
        self.assertNotIn('no_rekening',record.values)
        result=analyze_monitoring_model(self.state,**args)
        self.assertEqual(result['model']['status'],'scored')
        self.assertEqual(result['model']['record_id'],self.cfg['facts'][0])
        self.assertEqual(result['model']['dataset_id'],self.cfg['dataset'])

    def test_record_change_invalid_and_range_never_reuses_score(self):
        from src.auth.actions import analyze_monitoring_model
        for index,status in ((0,'scored'),(1,'invalid_input'),(2,'out_of_training_range'),(0,'scored')):
            result=analyze_monitoring_model(self.state,detail_code=self.code(index),expected_publication_id=self.cfg['publication'],connection_factory=self.factory)
            self.assertEqual(result['model']['status'],status)
            if index:self.assertIsNone(result['model']['class_1_score'])

    def test_stale_version_refused_before_model(self):
        from src.auth.actions import analyze_monitoring_model
        with patch.object(policy,'engine') as engine:
            result=analyze_monitoring_model(self.state,detail_code=self.code(0),expected_publication_id=self.cfg['publication']+1000,connection_factory=self.factory)
        self.assertEqual(result['status'],'stale_version');engine.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
