"""Read private ZIP in memory; verify held-out/Colab evidence. No DB or training."""
import hashlib
import io
import json
import math
from pathlib import Path
import stat
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
MEMBERS={'manifest.json','train.json','test.json','parity_examples.json'}
MAX_MEMBER=1_000_000
MAX_TOTAL=4_000_000
SCORE_ATOL=1e-12
FEATURE_ATOL=1e-12
FEATURE_RTOL=1e-12
METRIC_ATOL=1e-12
ORIGINAL_HASH_PROTOCOL="CSV UTF-8; index=True; float_format=%.17g; lineterminator=LF; target_terlambat; SHA-256"


def _json(content):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate JSON key')
            result[key]=value
        return result
    def invalid(value):raise ValueError('Nonfinite JSON number')
    return json.loads(content,object_pairs_hook=pairs,parse_constant=invalid)


def read_bundle(content,*,expected_model_sha):
    if len(content)>MAX_TOTAL:raise ValueError('Archive exceeds size limit')
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        infos=archive.infolist()
        if len(infos)!=4 or {i.filename for i in infos}!=MEMBERS:
            raise ValueError('Unexpected/duplicate ZIP member names')
        if sum(i.file_size for i in infos)>MAX_TOTAL:raise ValueError('Expanded ZIP exceeds limit')
        for info in infos:
            if (info.file_size>MAX_MEMBER or info.flag_bits&1 or info.is_dir()
                or stat.S_ISLNK(info.external_attr>>16)
                or info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                or info.file_size/max(1,info.compress_size)>200):
                raise ValueError('Unsafe ZIP member')
        contents={i.filename:archive.read(i) for i in infos}  # bounded sizes + CRC, never extract
    manifest=_json(contents['manifest.json'])
    if manifest['model_sha256']!=expected_model_sha:raise ValueError('Evidence bound to different model')
    hashes=manifest['files_sha256']
    if set(hashes)!=MEMBERS-{'manifest.json'}:raise ValueError('Incomplete file hash manifest')
    for name,sha in hashes.items():
        if hashlib.sha256(contents[name]).hexdigest()!=sha:raise ValueError('ZIP member hash mismatch')
    return dict(zip_sha256=hashlib.sha256(content).hexdigest(),manifest=manifest,
                member_hashes=hashes,data={n:_json(contents[n]) for n in hashes})


def frame_from_payload(payload,metadata):
    import pandas as pd
    from src.services.model_features import FEATURES,DTYPES
    if payload['columns']!=metadata['features_order'] or payload['columns']!=list(FEATURES):
        raise ValueError('Feature order mismatch')
    if payload['dtypes']!=metadata['feature_dtypes'] or payload['dtypes']!=DTYPES:
        raise ValueError('Feature dtype specification mismatch')
    rows,indices,labels=payload['features'],payload['index'],payload['labels']
    if not rows or not len(rows)==len(indices)==len(labels):raise ValueError('Row/index/label length mismatch')
    if any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=len(indices):
        raise ValueError('Invalid/repeated session index')
    if any(type(y) is not int or y not in (0,1) for y in labels):raise ValueError('Labels must be integer 0/1')
    for row in rows:
        if len(row)!=6:raise ValueError('Six features required')
        for key,value in zip(FEATURES,row):
            if type(value) not in (int,float) or not math.isfinite(value):raise ValueError('Invalid numeric feature')
            if DTYPES[key]=='int64' and (value!=int(value) or not -(2**63)<=value<2**63):
                raise ValueError('Fractional or overflowing int64')
            if value<0 or (key!='bi_margin' and value==0):raise ValueError('Invalid feature domain')
    frame=pd.DataFrame(rows,columns=FEATURES,index=indices).astype(DTYPES)
    return frame,pd.Series(labels,index=indices,dtype='int64')


def original_split_hash(x,y):
    """User-supplied original frame_digest protocol; never reorder/reset rows."""
    import pandas as pd
    from src.services.model_features import FEATURES,DTYPES
    if not isinstance(x,pd.DataFrame) or x.dtypes.astype(str).to_dict()!=DTYPES:
        raise ValueError('Original split hash requires exact feature dtypes')
    if not isinstance(y,pd.Series) or str(y.dtype)!='int64' or not y.index.equals(x.index):
        raise ValueError('Original split hash requires aligned int64 labels')
    frame=x.loc[:,list(FEATURES)].copy()
    frame['target_terlambat']=y
    content=frame.to_csv(index=True,float_format='%.17g',lineterminator='\n').encode('utf-8')
    return hashlib.sha256(content).hexdigest()


def verify_original_hash(x,y,metadata_hash,recorded):
    computed=original_split_hash(x,y)
    if (computed!=metadata_hash or recorded['declared']!=metadata_hash
        or recorded['observed']!=computed or recorded['verified'] is not True):
        raise ValueError('Independently computed original split hash mismatch')
    return dict(metadata_hash=metadata_hash,computed_hash=computed,
                manifest_observed_matches=True,independently_recomputed=True,
                protocol=ORIGINAL_HASH_PROTOCOL,feature_dtypes=x.dtypes.astype(str).to_dict(),
                target_dtype=str(y.dtype),row_order_preserved=True,index_preserved=True)


def verify_split_hashes(path):
    """Targeted continuation: original CSV hashes only, no model load/inference."""
    folder=ROOT/'models/lightgbm_6fitur'
    metadata=_json((folder/'metadata_model.json').read_bytes())
    model_sha=hashlib.sha256((folder/'lightgbm_6fitur.joblib').read_bytes()).hexdigest()
    if model_sha!=metadata['model_sha256']:raise ValueError('Model hash mismatch')
    bundle=read_bundle(Path(path).read_bytes(),expected_model_sha=model_sha)
    result={};indices={}
    for split in ('train','test'):
        x,y=frame_from_payload(bundle['data'][split+'.json'],metadata)
        if len(x)!=metadata['data'][split+'_records'] or len(x)!=bundle['manifest'][split+'_records']:
            raise ValueError('Split record count mismatch')
        result[split]=dict(records=len(x),**verify_original_hash(x,y,metadata['data'][split+'_sha256'],
                          bundle['manifest']['original_split_hashes'][split]))
        indices[split]=set(x.index)
    if indices['train']&indices['test']:raise ValueError('Split index overlap')
    if indices['train']|indices['test']!=set(range(metadata['data']['model_records'])):
        raise ValueError('Recovered split index coverage mismatch')
    return dict(status='original_split_hashes_verified',zip_sha256=bundle['zip_sha256'],
                model_sha256=model_sha,member_hashes_verified=bundle['member_hashes'],
                original_split_hashes=result,protocol_source='user_supplied_original_notebook_protocol_2026-11-05',
                recovery='model loaded from export; split recovered according to notebook; independently matched hashes',
                original_colab_session_claimed_alive=False,model_loaded=False,inference_rerun=False,
                database_accessed=False,training_executed=False)


def verify_evidence(path):
    import numpy as np
    from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,confusion_matrix
    from scripts.inspect_lightgbm_export import inspect_export
    from src.services.model_features import FEATURES,feature_frame,transform_record
    folder=ROOT/'models/lightgbm_6fitur'
    metadata=_json((folder/'metadata_model.json').read_bytes())
    bundle=read_bundle(Path(path).read_bytes(),expected_model_sha=metadata['model_sha256'])
    manifest=bundle['manifest'];data=bundle['data']
    if manifest['schema']!='bmt-model-evidence-v1':raise ValueError('Evidence schema mismatch')
    if manifest['packages']!=metadata['environment']['packages']:raise ValueError('Colab package versions mismatch')
    model,inspection=inspect_export(folder)
    if not all(inspection['checks'].values()):raise ValueError('Estimator inspection failed')
    frames={};ranges={};hash_status={}
    for split in ('train','test'):
        x,y=frame_from_payload(data[split+'.json'],metadata)
        if len(x)!=metadata['data'][split+'_records'] or len(x)!=manifest[split+'_records']:
            raise ValueError('Split row count mismatch')
        if (x['bi_jangka_waktu']==300).any():raise ValueError('Training exclusion differs from export')
        for derived,expected in (
            ('nilai_pinjaman_per_hari_kontrak',x['jml_pinjaman']/x['durasi_kontrak_hari']),
            ('hari_per_unit_tenor',x['durasi_kontrak_hari']/x['bi_jangka_waktu'])):
            if not np.allclose(x[derived],expected,rtol=FEATURE_RTOL,atol=FEATURE_ATOL):
                raise ValueError('Derived feature arithmetic mismatch')
        frames[split]=(x,y)
        hash_status[split]=verify_original_hash(x,y,metadata['data'][split+'_sha256'],
                                               manifest['original_split_hashes'][split])
    train,train_y=frames['train'];test,test_y=frames['test']
    overlap=set(train.index)&set(test.index)
    if overlap or manifest['index_overlap_count']!=len(overlap):raise ValueError('Split index overlap')
    if set(train.index)|set(test.index)!=set(range(metadata['data']['model_records'])):
        raise ValueError('Recovered reset-index coverage differs')
    for key in FEATURES:
        observed=dict(min=float(train[key].min()),max=float(train[key].max()))
        declared=manifest['training_ranges'][key];stored=inspection['stored_feature_infos'][key]
        if not all(math.isclose(observed[k],declared[k],rel_tol=FEATURE_RTOL,abs_tol=FEATURE_ATOL) for k in observed):
            raise ValueError('Training range mismatch')
        if not np.allclose([observed['min'],observed['max']],[stored['min_value'],stored['max_value']],rtol=FEATURE_RTOL,atol=FEATURE_ATOL):
            raise ValueError('Training envelope differs from fitted estimator')
        ranges[key]=observed
    evidence=data['test.json'];colab_class=np.asarray(evidence['predicted_class']);colab_score=np.asarray(evidence['positive_class_score'],dtype=float)
    if (len(colab_class)!=len(test) or colab_score.shape!=(len(test),)
        or any(type(v) is not int or v not in (0,1) for v in evidence['predicted_class'])
        or not np.isfinite(colab_score).all() or ((colab_score<0)|(colab_score>1)).any()):
        raise ValueError('Invalid held-out predictions or scores')
    local_class=model.predict(test,validate_features=True)
    local_score=model.predict_proba(test,validate_features=True)[:,model.classes_.tolist().index(1)]
    metrics=lambda y,p,s:dict(Accuracy=float(accuracy_score(y,p)),Precision=float(precision_score(y,p)),
                            Recall=float(recall_score(y,p)),F1=float(f1_score(y,p)),ROC_AUC=float(roc_auc_score(y,s)))
    colab_metrics=metrics(test_y,colab_class,colab_score);local_metrics=metrics(test_y,local_class,local_score)
    metric_matches={key:all(math.isclose(v,other[key],rel_tol=0,abs_tol=METRIC_ATOL)
                           for other in (metadata['validation']['test_metrics'],manifest['metrics'],local_metrics))
                    for key,v in colab_metrics.items()}
    cm=confusion_matrix(test_y,colab_class,labels=[0,1]).tolist()
    cm_local=confusion_matrix(test_y,local_class,labels=[0,1]).tolist()
    if not all(metric_matches.values()) or not cm==metadata['validation']['confusion_matrix']==manifest['confusion_matrix']==cm_local:
        raise ValueError('Evaluation mismatch')
    mismatched=int((local_class!=colab_class).sum());max_score_diff=float(np.max(np.abs(local_score-colab_score)))
    if mismatched or not np.allclose(local_score,colab_score,rtol=0,atol=SCORE_ATOL):
        raise ValueError('Local inference differs from Colab')
    examples=data['parity_examples.json'];max_feature_diff=0.0;max_parity_score_diff=0.0
    if not examples:raise ValueError('No raw preprocessing evidence')
    for example in examples:
        index=example['session_index']
        if index not in test.index:raise ValueError('Parity example not in supplied test split')
        if example['source_kind']!='historical':raise ValueError('Unexpected raw parity source')
        observed=transform_record(example['raw'],source_kind='historical');expected=example['expected_features']
        if set(expected)!=set(FEATURES):raise ValueError('Parity feature schema mismatch')
        for key in FEATURES:
            a,b=observed[key],expected[key]
            if not math.isfinite(b):raise ValueError('Nonfinite parity feature')
            if key in ('bi_jangka_waktu','jml_pinjaman','durasi_kontrak_hari'):
                if a!=b:raise ValueError('Integer parity mismatch')
            elif not math.isclose(a,b,rel_tol=FEATURE_RTOL,abs_tol=FEATURE_ATOL):
                raise ValueError('Float parity mismatch')
            if not math.isclose(b,test.loc[index,key],rel_tol=FEATURE_RTOL,abs_tol=FEATURE_ATOL):
                raise ValueError('Parity example not aligned with test features')
            max_feature_diff=max(max_feature_diff,float(abs(a-b)))
        sample=feature_frame([example['raw']],source_kind='historical')
        label=int(model.predict(sample,validate_features=True)[0]);score=float(model.predict_proba(sample,validate_features=True)[0,1])
        if label!=example['expected_class'] or label!=int(colab_class[list(test.index).index(index)]):
            raise ValueError('Parity class mismatch')
        diff=abs(score-example['expected_positive_score'])
        if diff>SCORE_ATOL:raise ValueError('Parity score mismatch')
        max_parity_score_diff=max(max_parity_score_diff,diff)
    return dict(status='local_colab_matches_original_hashes_verified',zip_sha256=bundle['zip_sha256'],
        member_hashes_verified=bundle['member_hashes'],model_sha256=inspection['model_sha256'],
        provenance=dict(source='user_statement_2026-11-05',model_loaded_from_original_export=True,
            training_rerun=False,split_reconstructed_according_to_notebook=True,
            original_colab_session_claimed_alive=False,
            raw_evidence='df_raw; exclude tenor 300 then reset index, as legacy experiment',
            independently_verified_recovery_process=False),
        original_split_hashes=hash_status,train_records=len(train),test_records=len(test),
        train_label_counts={str(k):int(v) for k,v in train_y.value_counts().items()},
        test_label_counts={str(k):int(v) for k,v in test_y.value_counts().items()},
        disjoint_session_indices=True,reset_index_coverage=True,index_is_contract_id=False,
        training_ranges_from_supplied_X_train=ranges,training_ranges_match_booster=True,
        colab_metrics_recomputed=colab_metrics,local_metrics=local_metrics,metrics_match_metadata=metric_matches,
        confusion_matrix=cm,test_class_mismatches=mismatched,test_score_max_abs_difference=max_score_diff,
        score_tolerance=dict(rtol=0,atol=SCORE_ATOL),metric_tolerance=dict(rtol=0,atol=METRIC_ATOL),
        parity_examples=len(examples),parity_feature_max_abs_difference=max_feature_diff,
        parity_score_max_abs_difference=max_parity_score_diff,
        feature_tolerance=dict(integer='exact',float_rtol=FEATURE_RTOL,float_atol=FEATURE_ATOL),
        preprocessing_raw_coverage='only supplied examples, not all 742 held-out raw records',
        python_audit=inspection['python_audit'],python_export=inspection['python_export'],
        python_patch_exact=inspection['python_patch_exact'],production_records_scored=0,
        database_accessed=False,training_executed=False)


def main():
    if Path(sys.prefix).resolve()!=(ROOT/'venv/lightgbm_6fitur_audit').resolve():
        raise ValueError('Use the existing audit venv')
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split-hashes-only',action='store_true',help='No model load or inference; reuse previous parity evidence')
    args=parser.parse_args()
    if args.split_hashes_only:
        result=verify_split_hashes(ROOT/'models/lightgbm_6fitur/evidence/evidence_additional.zip')
        out=ROOT/'docs/screenshots/model-split-hash-verification';out.mkdir(parents=True,exist_ok=True)
        (out/'split-hashes.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2));return
    result=verify_evidence(ROOT/'models/lightgbm_6fitur/evidence/evidence_additional.zip')
    out=ROOT/'docs/screenshots/model-colab-verification';out.mkdir(parents=True,exist_ok=True)
    (out/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','train_records','test_records','test_class_mismatches',
        'test_score_max_abs_difference','parity_examples','parity_feature_max_abs_difference','parity_score_max_abs_difference','colab_metrics_recomputed','confusion_matrix')},indent=2))


if __name__=='__main__':main()
