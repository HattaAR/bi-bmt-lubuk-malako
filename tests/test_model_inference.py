"""Synthetic service policy tests; never opens database or scores active records."""
from dataclasses import replace
from datetime import date
import importlib
import unittest
from unittest.mock import patch

from src.services.model_features import PREPROCESSING_VERSION

try:
    service=importlib.import_module('src.services.model_inference')
except ModuleNotFoundError:
    service=None


def values(**updates):
    return dict(bi_jangka_waktu=12,jml_pinjaman=12_000_000,bi_margin=1.25,
                tgl_realisasi=date(2024,1,31),tgl_jatuh_tempo=date(2025,1,31))|updates


class InferencePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if service is not None:
            cls.engine=service.LightGBMInference.load_default()

    def setUp(self):
        self.assertIsNotNone(service,'Central inference service has not been implemented')

    def record(self,**updates):
        return service.InferenceRecord(record_id=1,dataset_id=9001,values=values(**updates))

    def test_valid_identity_versions_score_and_unknown_revision_limit(self):
        raw=self.record();result=self.engine.predict([raw])[0]
        self.assertEqual(result.status,'scored')
        self.assertEqual((result.record_id,result.dataset_id),(1,9001))
        self.assertEqual(result.preprocessing_version,PREPROCESSING_VERSION)
        self.assertIn(service.MODEL_SHA256,result.model_version)
        self.assertTrue(0<=result.class_1_score<=1)
        self.assertIn('maturity_revision_history_unknown',result.limitations)
        self.assertIn('uncalibrated_model_output',result.limitations)
        self.assertEqual(raw.values,values())

    def test_invalid_inputs_abstain_with_field_reason(self):
        for changes in (dict(bi_margin=None),dict(bi_jangka_waktu=0),dict(jml_pinjaman=0),
                        dict(tgl_jatuh_tempo='01/02/2025'),dict(tgl_jatuh_tempo='2024-01-31'),
                        dict(tgl_jatuh_tempo=None),dict(bi_margin=float('inf')),
                        dict(jml_pinjaman=12_000_000.1),dict(model_input_status='ineligible')):
            with self.subTest(changes=changes):
                result=self.engine.predict([self.record(**changes)])[0]
                self.assertEqual(result.status,'invalid_input')
                self.assertIsNone(result.class_1_score)
                self.assertTrue(result.reasons)

    def test_range_limits_are_inclusive_and_not_clipped(self):
        for margin in (0,6):
            self.assertEqual(self.engine.predict([self.record(bi_margin=margin)])[0].status,'scored')
        result=self.engine.predict([self.record(bi_margin=6.0000001)])[0]
        self.assertEqual(result.status,'out_of_training_range')
        self.assertIn('bi_margin',result.out_of_range_features)
        self.assertIsNone(result.class_1_score)
        tenor=self.engine.predict([self.record(bi_jangka_waktu=300)])[0]
        self.assertEqual(tenor.status,'out_of_training_range')
        self.assertIn('bi_jangka_waktu',tenor.out_of_range_features)

    def test_revised_maturity_requires_verified_original(self):
        raw=replace(self.record(),maturity_revision_status='revised')
        result=self.engine.predict([raw])[0]
        self.assertEqual(result.status,'revised_maturity_unverified')
        self.assertIsNone(result.class_1_score)
        fixed=replace(raw,verified_original_maturity=date(2025,1,31))
        self.assertEqual(self.engine.predict([fixed])[0].status,'scored')
        changed=replace(raw,values=values(tgl_jatuh_tempo=date(2026,1,31)),verified_original_maturity=date(2025,1,31))
        with patch.object(self.engine,'_scores',wraps=self.engine._scores) as estimator:
            result=self.engine.predict([changed])[0]
        self.assertEqual(result.status,'scored')
        self.assertEqual(estimator.call_args.args[0].iloc[0]['durasi_kontrak_hari'],366)
        invalid=replace(raw,verified_original_maturity='01/02/2025')
        self.assertEqual(self.engine.predict([invalid])[0].status,'invalid_input')
        self.assertEqual(self.engine.predict([replace(raw,maturity_revision_status='untrusted')])[0].status,'invalid_input')

    def test_batch_keeps_records_and_refuses_mixed_datasets(self):
        raw=self.record();bad=replace(raw,record_id=2,values=values(bi_margin=None))
        results=self.engine.predict([raw,bad])
        self.assertEqual([r.record_id for r in results],[1,2])
        self.assertEqual([r.status for r in results],['scored','invalid_input'])
        mixed=self.engine.predict([raw,replace(raw,record_id=2,dataset_id=9002)])
        self.assertTrue(all(r.status=='invalid_input' and 'dataset_mismatch' in r.reasons for r in mixed))
        self.assertEqual(self.engine.predict([]),[])

    def test_model_failures_do_not_escape_or_expose_paths(self):
        from pathlib import Path
        engine=service.LightGBMInference.load(Path('does-not-exist-private-location'))
        result=engine.predict([self.record()])[0]
        self.assertEqual(result.status,'model_unavailable')
        self.assertIsNone(result.class_1_score)
        self.assertNotIn('private-location',str(result))

    def test_bad_hash_never_deserializes(self):
        import joblib
        with patch.object(service,'MODEL_SHA256','0'*64),patch.object(joblib,'load') as loader:
            engine=service.LightGBMInference.load_default()
            self.assertEqual(engine.predict([self.record()])[0].status,'model_unavailable')
            loader.assert_not_called()

    def test_loading_and_prediction_failure_are_contained(self):
        import joblib
        with patch.object(joblib,'load',side_effect=RuntimeError('private source data')):
            broken=service.LightGBMInference.load_default()
        result=broken.predict([self.record()])[0]
        self.assertEqual(result.status,'model_unavailable')
        self.assertNotIn('private source data',str(result))
        with patch.object(self.engine._model,'predict_proba',side_effect=RuntimeError('private source data')):
            result=self.engine.predict([self.record()])[0]
        self.assertEqual(result.status,'model_unavailable')
        self.assertIsNone(result.class_1_score)

    def test_invalid_mapping_and_identities_are_contained(self):
        for record in (replace(self.record(),values=None),replace(self.record(),record_id=0),
                       replace(self.record(),record_id=True),replace(self.record(),dataset_id=0)):
            with self.subTest(record=record.record_id):
                result=self.engine.predict([record])[0]
                self.assertEqual(result.status,'invalid_input')
                self.assertIsNone(result.class_1_score)
        self.assertTrue(all(r.status=='invalid_input' for r in self.engine.predict([self.record(),self.record()])))

    def test_metadata_schema_and_versions_fail_before_deserialization(self):
        import json
        import joblib
        metadata=json.loads((service.DEFAULT_FOLDER/'metadata_model.json').read_text())
        for update in ({'positive_class':0},{'features_order':list(reversed(metadata['features_order']))},
                       {'environment':{'python':'3.13.18','packages':{}}}):
            with self.subTest(update=list(update)),patch.object(service.Path,'read_text',return_value=json.dumps(metadata|update)),patch.object(joblib,'load') as loader:
                engine=service.LightGBMInference.load_default()
                self.assertEqual(engine.predict([self.record()])[0].status,'model_unavailable')
                loader.assert_not_called()

    def test_inclusive_boundaries_across_all_six_features(self):
        from datetime import timedelta
        # Each tuple obeys derived arithmetic, touching the fitted envelope.
        cases=[(1,500000,0,14),(96,12000000,6,2922),
               (10,500000,1.25,305),(3,500000000,1.25,89),(20,12000000,1.25,153),
               (1,500000,1.25,31)]
        for tenor,principal,margin,days in cases:
            with self.subTest(tenor=tenor,days=days):
                result=self.engine.predict([self.record(bi_jangka_waktu=tenor,jml_pinjaman=principal,
                    bi_margin=margin,tgl_realisasi=date(2020,1,1),tgl_jatuh_tempo=date(2020,1,1)+timedelta(days=days))])[0]
                self.assertEqual(result.status,'scored')
        for field,change in [('bi_jangka_waktu',dict(bi_jangka_waktu=97)),
                             ('jml_pinjaman',dict(jml_pinjaman=499999)),
                             ('bi_margin',dict(bi_margin=6.000001))]:
            result=self.engine.predict([self.record(**change)])[0]
            self.assertEqual(result.status,'out_of_training_range')
            self.assertIn(field,result.out_of_range_features)

    def test_bad_model_output_and_unfitted_load_are_contained(self):
        import joblib
        import numpy as np
        with patch.object(joblib,'load',return_value=object()):
            broken=service.LightGBMInference.load_default()
        self.assertEqual(broken.predict([self.record()])[0].status,'model_unavailable')
        with patch.object(self.engine._model,'predict_proba',return_value=np.array([[float('nan'),0.5]])):
            result=self.engine.predict([self.record()])[0]
        self.assertEqual(result.status,'model_unavailable')
        self.assertIsNone(result.class_1_score)


if __name__=='__main__':unittest.main(verbosity=2)
