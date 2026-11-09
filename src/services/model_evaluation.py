"""Published research evidence registry. No deserialization or metrics invention."""
import hashlib
import json
from pathlib import Path
from .model_inference import MODEL_SHA256

METADATA_SHA256='818f15d4ec377aa66cc08e282d67b5e461da8e69976ed0d08026c19886c8a6f0'


def verified_evaluation(root):
    try:
        content=(Path(root)/'models/lightgbm_6fitur/metadata_model.json').read_bytes()
        if hashlib.sha256(content).hexdigest()!=METADATA_SHA256:return None
        meta=json.loads(content)
        if meta['model_sha256']!=MODEL_SHA256:return None
        return dict(model='LightGBM enam fitur',model_sha256=MODEL_SHA256,
            metrics=meta['validation']['test_metrics'],confusion_matrix=meta['validation']['confusion_matrix'],
            train_records=meta['data']['train_records'],test_records=meta['data']['test_records'],
            model_records=meta['data']['model_records'],split=meta['validation']['split'],
            seed=meta['validation']['seed'],features=meta['features_order'],
            preprocessing=meta['preprocessing'],parameters=meta['best_parameters'],
            verification='local_colab_742_classes_equal_max_score_difference_0',
            raw_colab_samples=8,calibrated=False,temporal_validation=False)
    except (OSError,ValueError,KeyError):return None
