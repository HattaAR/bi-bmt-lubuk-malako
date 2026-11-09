"""Run only in audit venv: actual trusted estimator, SYNTHETIC inputs only."""
from datetime import date
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.inspect_lightgbm_export import inspect_export,synthetic_smoke,ROOT
from src.services.model_features import FEATURES,DTYPES,FeatureValidationError,feature_frame,transform_record


class ModelExportTechnicalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model,cls.report=inspect_export(ROOT/'models/lightgbm_6fitur')

    def test_fitted_estimator_matches_metadata(self):
        self.assertTrue(all(self.report['checks'].values()))
        self.assertEqual(self.report['tree_count'],50)
        self.assertEqual(self.report['objective'],'binary')

    def test_synthetic_inference_finite_repeatable_not_colab_parity(self):
        result=synthetic_smoke(self.model)
        self.assertEqual(result['records'],3)
        self.assertTrue(result['repeatable'])
        self.assertFalse(result['colab_parity_verified'])
        self.assertEqual(result['production_records_scored'],0)

    def test_dataframe_schema_and_fractional_margin(self):
        frame=feature_frame([dict(bi_jangka_waktu=12,jml_pinjaman=1200,bi_margin=.015,
                                 tgl_realisasi=date(2024,1,1),tgl_jatuh_tempo=date(2025,1,1))])
        self.assertEqual(list(frame.columns),list(FEATURES))
        self.assertEqual(frame.dtypes.astype(str).to_dict(),DTYPES)
        self.assertEqual(frame.iloc[0]['bi_margin'],.015)

    def test_dataframe_missing_date_is_rejected(self):
        import pandas as pd
        with self.assertRaises(FeatureValidationError):
            transform_record(dict(bi_jangka_waktu=12,jml_pinjaman=1200,bi_margin=.015,
                                  tgl_realisasi=date(2024,1,1),tgl_jatuh_tempo=pd.NaT))

    def test_model_feature_envelope_is_not_historical_proxy(self):
        ranges=self.report['stored_feature_infos']
        self.assertEqual(ranges['hari_per_unit_tenor']['min_value'],7.65)
        self.assertEqual(ranges['hari_per_unit_tenor']['max_value'],31)

    def test_bad_hash_never_calls_joblib_load(self):
        import joblib
        meta=json.loads((ROOT/'models/lightgbm_6fitur/metadata_model.json').read_text())
        with patch.object(Path,'read_text',return_value=json.dumps(meta)),\
             patch.object(Path,'read_bytes',return_value=b'synthetic invalid model'),\
             patch.object(joblib,'load') as loader:
            with self.assertRaisesRegex(ValueError,'hash mismatch'):inspect_export(ROOT/'models/lightgbm_6fitur')
            loader.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
