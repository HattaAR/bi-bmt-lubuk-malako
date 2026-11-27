"""Trusted export inspection and SYNTHETIC inference only, no database imports."""
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import platform
import sys
import warnings

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/model-technical-readiness'


def inspect_export(folder):
    """Hash verified bytes are the same bytes deserialized (no file swap window)."""
    folder=Path(folder)
    metadata=json.loads((folder/'metadata_model.json').read_text(encoding='utf-8'))
    if metadata['model_file']!='lightgbm_6fitur.joblib':raise ValueError('Unexpected artifact filename')
    content=(folder/metadata['model_file']).read_bytes()
    sha=hashlib.sha256(content).hexdigest()
    if sha!=metadata['model_sha256']:raise ValueError('Model hash mismatch; no deserialization')
    versions={name:importlib.metadata.version(name) for name in metadata['environment']['packages']}
    if versions!=metadata['environment']['packages']:raise ValueError('Export package versions do not match; no deserialization')
    if tuple(sys.version_info[:2])!=tuple(map(int,metadata['environment']['python'].split('.')[:2])):
        raise ValueError('Python major/minor differs; no deserialization')
    import joblib
    from lightgbm import LGBMClassifier
    from sklearn.utils.validation import check_is_fitted
    from src.services.model_features import FEATURES
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        model=joblib.load(io.BytesIO(content))
    check_is_fitted(model)
    actual_params=model.get_params(deep=False)
    checks=dict(estimator_type=type(model) is LGBMClassifier,
                fitted=model.__sklearn_is_fitted__(),
                feature_names=list(model.feature_name_)==metadata['features_order']==list(FEATURES),
                feature_count=model.n_features_in_==len(FEATURES),
                classes=model.classes_.tolist()==metadata['classes_order']==[0,1],
                positive_class=metadata['positive_class']==1,
                objective=model.objective_=='binary',
                n_estimators=model.n_estimators_==metadata['estimator_parameters']['n_estimators'],
                tree_count=model.booster_.num_trees()==metadata['estimator_parameters']['n_estimators'],
                parameters=all(actual_params.get(k)==v for k,v in metadata['estimator_parameters'].items()),
                best_parameters=all(actual_params.get(k)==v for k,v in metadata['best_parameters'].items()),
                no_version_warning=not any(type(w.message).__name__=='InconsistentVersionWarning' for w in captured))
    details=dict(model_sha256=sha,hash_matches=True,python_export=metadata['environment']['python'],
                 python_audit=platform.python_version(),python_patch_exact=platform.python_version()==metadata['environment']['python'],
                 packages=versions,checks=checks,estimator_type=type(model).__module__+'.'+type(model).__name__,
                 feature_names=list(model.feature_name_),n_features=int(model.n_features_in_),
                 classes=model.classes_.tolist(),objective=model.objective_,
                 n_estimators=int(model.n_estimators_),tree_count=model.booster_.num_trees(),
                 actual_parameters=actual_params,
                 stored_feature_infos=model.booster_.dump_model().get('feature_infos',{}),
                 deserialization_warnings=[type(w.message).__name__ for w in captured],
                 predictions_on_production=False)
    return model,details


def synthetic_smoke(model):
    import numpy as np
    from src.services.model_features import feature_frame,DTYPES
    rows=[dict(bi_jangka_waktu=12,jml_pinjaman=12000000,bi_margin=1.5,
               tgl_realisasi='2024-01-31',tgl_jatuh_tempo='2025-01-31'),
          dict(bi_jangka_waktu=3,jml_pinjaman=9000000,bi_margin=0.015,
               tgl_realisasi='2024-02-29',tgl_jatuh_tempo='2024-05-31'),
          dict(bi_jangka_waktu=24,jml_pinjaman=24000000,bi_margin=0,
               tgl_realisasi='2023-12-31',tgl_jatuh_tempo='2025-12-31')]
    frame=feature_frame(rows)
    assert frame.dtypes.astype(str).to_dict()==DTYPES
    labels=model.predict(frame,validate_features=True)
    scores=model.predict_proba(frame,validate_features=True)
    assert scores.shape==(len(rows),2)
    assert np.isfinite(scores).all() and ((scores>=0)&(scores<=1)).all()
    assert np.allclose(scores.sum(axis=1),1)
    assert set(labels.tolist())<={0,1}
    assert np.array_equal(scores,model.predict_proba(frame,validate_features=True))
    return dict(source='synthetic_only',records=len(rows),feature_dtypes=frame.dtypes.astype(str).to_dict(),
                input=rows,features=frame.to_dict(orient='records'),labels=labels.tolist(),
                uncalibrated_estimator_scores=scores.tolist(),repeatable=True,
                colab_parity_verified=False,production_records_scored=0)


def main():
    expected=(ROOT/'venv/lightgbm_6fitur_audit').resolve()
    if Path(sys.prefix).resolve()!=expected:raise ValueError('Use the separate audit venv; application env is forbidden')
    OUT.mkdir(parents=True,exist_ok=True)
    model,report=inspect_export(ROOT/'models/lightgbm_6fitur')
    (OUT/'estimator.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
    if not all(report['checks'].values()):raise ValueError('Estimator does not match metadata; inspection recorded, smoke test stopped')
    smoke=synthetic_smoke(model)
    (OUT/'synthetic-smoke.json').write_text(json.dumps(smoke,indent=2),encoding='utf-8')
    print(json.dumps(dict(estimator_checks=report['checks'],python_patch_exact=report['python_patch_exact'],
                         synthetic_records=smoke['records'],colab_parity_verified=False,production_records_scored=0),indent=2))


if __name__=='__main__':main()
