"""Validate the single Colab cell using synthetic split/raw rows, no training."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from scripts.inspect_lightgbm_export import ROOT,inspect_export
from scripts.export_colab_lightgbm_evidence import export_evidence
from src.services.model_features import FEATURES,feature_frame,transform_record


class ColabEvidenceTests(unittest.TestCase):
    def test_cell_exports_verifiable_synthetic_parity_and_marks_missing_old_hash(self):
        import pandas as pd
        model,_=inspect_export(ROOT/'models/lightgbm_6fitur')
        rows=[dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_margin=1.5,
                   tgl_realisasi='2024-01-31',tgl_jatuh_tempo='2025-01-31'),
              dict(bi_jangka_waktu=3,jml_pinjaman=9000000,bi_margin=.015,
                   tgl_realisasi='2024-02-29',tgl_jatuh_tempo='2024-05-31'),
              dict(bi_jangka_waktu=24,jml_pinjaman=24000000,bi_margin=0,
                   tgl_realisasi='2023-12-31',tgl_jatuh_tempo='2025-12-31')]
        frame=feature_frame(rows);raw=pd.DataFrame(rows).rename(columns={'bi_margin':'bi_suku_bunga'})
        session=dict(model=model,X_train=frame.iloc[:1],X_test=frame.iloc[1:],
                     y_train=pd.Series([0],index=frame.index[:1]),
                     y_test=pd.Series([0,1],index=frame.index[1:]),raw=raw)
        bindings={key:key for key in ('model','X_train','X_test','y_train','y_test')}
        directory=ROOT/'docs/screenshots/model-technical-readiness';directory.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=directory) as temporary:
            folder=Path(temporary)
            for name in ('metadata_model.json','lightgbm_6fitur.joblib'):
                (folder/name).write_bytes((ROOT/'models/lightgbm_6fitur'/name).read_bytes())
            with redirect_stdout(io.StringIO()):archive_path=export_evidence(session,folder,bindings,raw_frame_name='raw')
            with zipfile.ZipFile(archive_path) as archive:
                manifest=json.loads(archive.read('manifest.json'))
                self.assertFalse(manifest['counts_match_metadata'])
                self.assertEqual(manifest['label_alignment'],dict(train='index_checked',test='index_checked'))
                self.assertIsNone(manifest['original_split_hashes']['train']['verified'])
                self.assertEqual(manifest['training_ranges']['bi_jangka_waktu'],dict(min=12,max=12))
                for name,sha in manifest['files_sha256'].items():
                    self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(),sha)
                examples=json.loads(archive.read('parity_examples.json'))
                self.assertEqual(len(examples),2)
                for example in examples:
                    vector=transform_record(example['raw'],source_kind=example['source_kind'])
                    for field in FEATURES:self.assertAlmostEqual(vector[field],example['expected_features'][field])
                    x=feature_frame([example['raw']],source_kind='historical')
                    self.assertEqual(int(model.predict(x,validate_features=True)[0]),example['expected_class'])
                    self.assertAlmostEqual(float(model.predict_proba(x,validate_features=True)[0,1]),example['expected_positive_score'])
                    self.assertIsNone(example['source_excel_row'])


if __name__=='__main__':unittest.main(verbosity=2)
