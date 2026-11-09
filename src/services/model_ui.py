"""Explicit deployment opt-in and artifact-only resource; no user/result cache."""
from functools import lru_cache
import os
from .model_inference import LightGBMInference, MODEL_SHA256, POLICY_VERSION
from .model_features import PREPROCESSING_VERSION


def enabled():
    target=os.getenv('BI_BMT_MODEL_UI_DATABASE','').strip()
    return (os.getenv('BI_BMT_MODEL_UI_ENABLED','0')=='1' and bool(target)
            and target==os.getenv('DB_NAME','').strip())


@lru_cache(maxsize=1)
def _resource(model_sha,preprocessing,policy):
    return LightGBMInference.load_default()


def engine():
    result=_resource(MODEL_SHA256,PREPROCESSING_VERSION,POLICY_VERSION)
    if result._model is None:_resource.cache_clear()  # failures can recover; never cache scores
    return result
