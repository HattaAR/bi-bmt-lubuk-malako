"""Integration environment/evidence tests. No application database or UI wiring."""
import importlib
import json
from pathlib import Path
import unittest

from scripts.verify_lightgbm_colab import read_bundle,frame_from_payload
from src.services.model_features import FEATURES,feature_frame
from src.services.model_inference import LightGBMInference,InferenceRecord,MODEL_SHA256,DEFAULT_FOLDER

try:
    checker=importlib.import_module('scripts.check_model_integration')
except ModuleNotFoundError:
    checker=None


class LocalAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(checker,'Local source alignment check not implemented')

    def test_source_order_lineage_and_experiment_exclusion_without_mutating_source(self):
        import pandas as pd
        raw=pd.DataFrame([
            dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_suku_bunga=1.25,
                 tgl_realisasi='31-Jan-2024',tgl_jatuh_tempo='31-Jan-2025',tgl_akhir_trans='31-Jan-2025'),
            dict(bi_jangka_waktu=300,jml_pinjaman=9000000,bi_suku_bunga=1.5,
                 tgl_realisasi='31-Jan-2024',tgl_jatuh_tempo='31-Jan-2025',tgl_akhir_trans='01-Feb-2025'),
            dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_suku_bunga=1.25,
                 tgl_realisasi='31-Jan-2024',tgl_jatuh_tempo='31-Jan-2025',tgl_akhir_trans='31-Jan-2025')])
        before=raw.copy(deep=True)
        prepared=checker.prepare_local_historical(raw)
        self.assertTrue(raw.equals(before))
        self.assertEqual(prepared['source_excel_rows'],[2,4])
        self.assertEqual(list(prepared['x'].index),[0,1])
        self.assertEqual(prepared['y'].tolist(),[0,0])
        self.assertEqual(len(prepared['raw_records']),2)  # identical-valued records retained
        self.assertTrue(prepared['x'].equals(feature_frame(prepared['raw_records'],source_kind='historical')))

    def test_local_notebook_invalid_dates_are_not_guessed(self):
        import pandas as pd
        raw=pd.DataFrame([dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_suku_bunga=1.25,
                               tgl_realisasi='01/02/2024',tgl_jatuh_tempo='31-Jan-2025',tgl_akhir_trans='31-Jan-2025')])
        with self.assertRaises(ValueError):checker.prepare_local_historical(raw)


class ColabServiceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=LightGBMInference.load_default()
        cls.meta=json.loads((DEFAULT_FOLDER/'metadata_model.json').read_text())
        cls.bundle=read_bundle((DEFAULT_FOLDER/'evidence/evidence_additional.zip').read_bytes(),expected_model_sha=MODEL_SHA256)

    def test_estimator_boundary_matches_all_742_colab_classes_and_scores(self):
        import numpy as np
        payload=self.bundle['data']['test.json'];x,_=frame_from_payload(payload,self.meta)
        scores,labels=self.engine._scores(x)
        np.testing.assert_array_equal(labels,payload['predicted_class'])
        np.testing.assert_allclose(scores,payload['positive_class_score'],rtol=0,atol=1e-12)
        self.assertEqual(float(np.max(np.abs(scores-payload['positive_class_score']))),0)

    def test_eight_raw_parity_samples_and_service_range_policy(self):
        import numpy as np
        examples=self.bundle['data']['parity_examples.json']
        for item in examples:
            with self.subTest(index=item['session_index']):
                frame=feature_frame([item['raw']],source_kind='historical')
                np.testing.assert_allclose(frame.iloc[0].tolist(),[item['expected_features'][n] for n in FEATURES],rtol=1e-12,atol=1e-12)
                scores,labels=self.engine._scores(frame)
                self.assertEqual(int(labels[0]),item['expected_class'])
                self.assertAlmostEqual(float(scores[0]),item['expected_positive_score'],delta=1e-12)
                request=InferenceRecord(item['session_index']+1,9001,item['raw'],source_kind='historical')
                result=self.engine.predict([request])[0]
                outside=[n for n in FEATURES if not self.engine._ranges[n][0]<=frame.iloc[0][n]<=self.engine._ranges[n][1]]
                if outside:
                    self.assertEqual(result.status,'out_of_training_range')
                    self.assertIsNone(result.class_1_score)
                else:
                    self.assertEqual(result.status,'scored')
                    self.assertAlmostEqual(result.class_1_score,item['expected_positive_score'],delta=1e-12)

    def test_local_alignment_rejects_source_count_mismatch(self):
        from unittest.mock import patch
        import pandas as pd
        from tests.test_model_inference import values
        raw=values();raw['bi_suku_bunga']=raw.pop('bi_margin');raw['tgl_akhir_trans']=raw['tgl_jatuh_tempo']
        # Real workbook container, synthetic rows supplied to parser; never edits source.
        path=DEFAULT_FOLDER.parents[1]/'data/raw/historis/SQLRESULT.XLS'
        with patch.object(pd,'read_excel',return_value=pd.DataFrame([raw])):
            with self.assertRaisesRegex(ValueError,'record count'):
                checker.check_local_alignment(path,self.bundle,self.meta)


class ApplicationCompatibilityTests(unittest.TestCase):
    def test_application_dependencies_and_bi_survive_unavailable_model(self):
        from decimal import Decimal
        import pandas as pd
        import streamlit
        import plotly.graph_objects as go
        from src.database.active_kpis import _summarize
        from src.auth.passwords import hash_password,verify_password
        # Rendering/serialization and authentication dependencies coexist with model pins.
        frame=pd.DataFrame({'amount':[Decimal('20.00')],'category':['KL']})
        self.assertIn('KL',go.Figure(go.Bar(x=frame['category'],y=[20])).to_json())
        self.assertEqual(streamlit.__version__,'1.66.1')
        self.assertTrue(verify_password(hash_password('synthetic-test-only-not-an-account'),'synthetic-test-only-not-an-account'))
        unavailable=LightGBMInference.load(Path('missing-synthetic-artifact'))
        self.assertEqual(unavailable.predict([InferenceRecord(1,9001,dict(bi_jangka_waktu=12,jml_pinjaman=12000000,
            bi_margin=1.25,tgl_realisasi='2024-01-31',tgl_jatuh_tempo='2025-01-31'))])[0].status,'model_unavailable')
        groups=[dict(category='KL',contracts=1,original_principal=Decimal('100.00'),outstanding_principal=Decimal('20.00'),
                     overdue_principal=Decimal('3.00'),contracts_with_arrears=1)]
        result=_summarize({'dataset_version_id':9001},{'marketing_id':None,'sector_id':None},groups)
        self.assertEqual(result['kpis']['npf_percent'],Decimal('100'))
        self.assertEqual(result['kpis']['outstanding_principal'],Decimal('20.00'))


if __name__=='__main__':unittest.main(verbosity=2)
