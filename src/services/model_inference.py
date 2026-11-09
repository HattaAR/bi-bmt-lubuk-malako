"""Trusted, optional LightGBM inference. No Streamlit, database or Excel access.

Callers supply internal record identities and one already resolved dataset.
Only application-controlled artifact paths are supported; never upload joblib.
Errors are contained as machine-readable outcomes, without raw values or paths.
"""
from dataclasses import dataclass, replace
from datetime import date
import hashlib
import importlib.metadata
import io
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType
from typing import Mapping
import warnings

from .model_features import FEATURES, DTYPES, PREPROCESSING_VERSION, FeatureValidationError, transform_record

MODEL_SHA256='30966c55b2fd13cf5a4022ab8962c7b4d82a2e5624fd85ccb3bbe8cf4a0d9c86'
MODEL_PACKAGES=MappingProxyType({'lightgbm':'4.6.0','scikit-learn':'1.6.1','numpy':'2.4.6',
                                'pandas':'2.2.3','scipy':'1.16.3','joblib':'1.6.0','xlrd':'2.0.2'})
POLICY_VERSION='six-feature-abstention-v1-20261108'
DEFAULT_FOLDER=Path(__file__).resolve().parents[2]/'models/lightgbm_6fitur'


@dataclass(frozen=True)
class InferenceRecord:
    record_id: int
    dataset_id: int
    values: Mapping
    source_kind: str='active'
    maturity_revision_status: str='unknown'
    verified_original_maturity: date | str | None=None


@dataclass(frozen=True)
class InferenceResult:
    record_id: int
    dataset_id: int
    model_version: str
    preprocessing_version: str=PREPROCESSING_VERSION
    policy_version: str=POLICY_VERSION
    status: str='invalid_input'
    reasons: tuple[str,...]=()
    limitations: tuple[str,...]=('uncalibrated_model_output',)
    out_of_range_features: tuple[str,...]=()
    class_1_score: float | None=None
    predicted_class: int | None=None

    @property
    def eligible(self):
        return self.status=='scored'


class _ArtifactError(ValueError):
    pass


class LightGBMInference:
    """One immutable artifact per service instance; no global result/cache state.

    ``load`` contains optional dependency/artifact failures. ``predict`` returns
    one result per input in order, rejecting mixed datasets for the whole batch.
    This service neither resolves publications nor authenticates users; future
    protected callers must provide a single authorized publication snapshot.
    """
    def __init__(self,model=None,ranges=None,*,error=None,python_patch_differs=False):
        self._model=model
        self._ranges=MappingProxyType(dict(ranges or {}))
        self._error=error
        self._python_patch_differs=python_patch_differs
        self.model_version='lightgbm-6fitur-v1:sha256:'+MODEL_SHA256

    @classmethod
    def load_default(cls):
        return cls.load(DEFAULT_FOLDER)

    @classmethod
    def load(cls,folder):
        """Verify exact bytes before unpickling, then validate fitted schema.

        Pinning the model digest independently of adjacent metadata prevents a
        modified metadata/model pair from authorizing a new pickle implicitly.
        Model dependencies import only here so their absence never breaks BI.
        """
        try:
            folder=Path(folder)
            meta=json.loads((folder/'metadata_model.json').read_text(encoding='utf-8'))
            if meta['model_file']!='lightgbm_6fitur.joblib':
                raise _ArtifactError('artifact_schema_mismatch')
            content=(folder/'lightgbm_6fitur.joblib').read_bytes()
            if meta['model_sha256']!=MODEL_SHA256 or hashlib.sha256(content).hexdigest()!=MODEL_SHA256:
                raise _ArtifactError('artifact_hash_mismatch')
            if (meta['features_order']!=list(FEATURES) or meta['feature_dtypes']!=DTYPES
                or meta['classes_order']!=[0,1] or meta['positive_class']!=1 or meta['artifact_version']!=1):
                raise _ArtifactError('artifact_schema_mismatch')
            if (meta['environment']['packages']!=MODEL_PACKAGES
                or any(importlib.metadata.version(n)!=v for n,v in MODEL_PACKAGES.items())):
                raise _ArtifactError('environment_mismatch')
            export_python=meta['environment']['python']
            if sys.version_info[:2]!=tuple(map(int,export_python.split('.')[:2])):
                raise _ArtifactError('environment_mismatch')
            import joblib
            from lightgbm import LGBMClassifier
            from sklearn.utils.validation import check_is_fitted
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter('always')
                model=joblib.load(io.BytesIO(content))
            if any(type(w.message).__name__=='InconsistentVersionWarning' for w in captured):
                raise _ArtifactError('environment_mismatch')
            check_is_fitted(model)
            if (type(model) is not LGBMClassifier or model.feature_name_!=list(FEATURES)
                or model.n_features_in_!=6 or model.classes_.tolist()!=[0,1]
                or model.objective_!='binary' or model.booster_.num_trees()!=meta['estimator_parameters']['n_estimators']
                or any(model.get_params(deep=False).get(k)!=v for k,v in meta['estimator_parameters'].items())):
                raise _ArtifactError('artifact_schema_mismatch')
            infos=model.booster_.dump_model()['feature_infos']
            ranges={n:(infos[n]['min_value'],infos[n]['max_value']) for n in FEATURES}
            if any(not math.isfinite(lo) or not math.isfinite(hi) or lo>hi for lo,hi in ranges.values()):
                raise _ArtifactError('artifact_range_invalid')
            return cls(model,ranges,python_patch_differs=sys.version.split()[0]!=export_python)
        except FileNotFoundError:
            return cls(error='artifact_missing')
        except (ImportError,importlib.metadata.PackageNotFoundError):
            return cls(error='dependency_unavailable')
        except _ArtifactError as error:
            return cls(error=str(error))
        except Exception:
            return cls(error='model_load_failed')

    def _scores(self,frame):
        """Validated estimator boundary, also used by offline evidence regression.

        Range/revision policy belongs to predict(), not this private boundary.
        This boundary is not an alternative production scoring API.
        """
        import numpy as np
        if (list(frame.columns)!=list(FEATURES) or frame.dtypes.astype(str).to_dict()!=DTYPES
            or not np.isfinite(frame.to_numpy(dtype=float)).all()):
            raise ValueError('feature_schema_mismatch')
        scores=self._model.predict_proba(frame,validate_features=True)
        labels=self._model.predict(frame,validate_features=True)
        if (scores.shape!=(len(frame),2) or labels.shape!=(len(frame),)
            or not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any()
            or not np.allclose(scores.sum(axis=1),1,rtol=0,atol=1e-12)
            or not np.isin(labels,[0,1]).all()):
            raise ValueError('invalid_model_output')
        return scores[:,self._model.classes_.tolist().index(1)],labels

    def predict(self,records):
        records=list(records)
        if not records:return []
        results=[];features=[];eligible_positions=[]
        identities=[(r.dataset_id,r.record_id) for r in records]
        mixed=any(r.dataset_id!=records[0].dataset_id for r in records)
        valid_identities=all(type(v) is int and v>0 for pair in identities for v in pair)
        duplicate=valid_identities and len(set(identities))!=len(identities)
        for record in records:
            limits=['uncalibrated_model_output']
            if record.maturity_revision_status=='unknown':limits.append('maturity_revision_history_unknown')
            if self._python_patch_differs:limits.append('python_patch_differs_from_export')
            result=InferenceResult(record.record_id,record.dataset_id,self.model_version,limitations=tuple(limits))
            if mixed or duplicate or any(type(v) is not int or v<=0 for v in (record.record_id,record.dataset_id)):
                reason='dataset_mismatch' if mixed else 'duplicate_record_identity' if duplicate else 'invalid_identity'
                results.append(replace(result,reasons=(reason,)));continue
            if record.maturity_revision_status not in ('unknown','not_revised','revised'):
                results.append(replace(result,reasons=('invalid_maturity_revision_status',)));continue
            if record.maturity_revision_status=='revised' and record.verified_original_maturity is None:
                results.append(replace(result,status='revised_maturity_unverified',reasons=('verified_original_maturity_required',)));continue
            try:
                raw=dict(record.values)
                if record.maturity_revision_status=='revised':
                    raw['tgl_jatuh_tempo']=record.verified_original_maturity
                values=transform_record(raw,source_kind=record.source_kind)
            except FeatureValidationError as error:
                results.append(replace(result,reasons=(f'{error.field}:{error.reason}',)));continue
            except (ValueError,TypeError,OverflowError):
                results.append(replace(result,reasons=('invalid_source_input',)));continue
            if self._error or self._model is None:
                results.append(replace(result,status='model_unavailable',reasons=(self._error or 'model_not_loaded',)));continue
            outside=tuple(n for n in FEATURES if not self._ranges[n][0]<=values[n]<=self._ranges[n][1])
            if outside:
                results.append(replace(result,status='out_of_training_range',reasons=('outside_training_envelope',),out_of_range_features=outside));continue
            eligible_positions.append(len(results));features.append(values);results.append(result)
        if features:
            try:
                import pandas as pd
                frame=pd.DataFrame(features,columns=FEATURES).astype(DTYPES)
                scores,labels=self._scores(frame)
                for position,score,label in zip(eligible_positions,scores,labels):
                    results[position]=replace(results[position],status='scored',class_1_score=float(score),predicted_class=int(label))
            except Exception:
                for position in eligible_positions:
                    results[position]=replace(results[position],status='model_unavailable',reasons=('inference_failed',))
        return results
