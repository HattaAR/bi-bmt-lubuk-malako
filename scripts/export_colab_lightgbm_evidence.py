# Satu sel Colab: salin SELURUH berkas ini ke sesi ekspor yang sama.
# Tidak melakukan fit, tuning, split ulang, deduplikasi, atau pemasangan library.
import hashlib
import io
import json
from pathlib import Path
import platform
import zipfile


def export_evidence(session,artifact_dir,bindings,*,raw_frame_name=None,original_hash_name=None):
    """Explicit existing variable bindings; never guesses split membership."""
    import importlib.metadata
    import joblib
    import numpy as np
    import pandas as pd
    from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,confusion_matrix

    folder=Path(artifact_dir)
    meta=json.loads((folder/'metadata_model.json').read_text())
    model_bytes=(folder/meta['model_file']).read_bytes()
    sha=hashlib.sha256(model_bytes).hexdigest()
    if sha!=meta['model_sha256']:raise ValueError('SHA model berbeda; berhenti sebelum load')
    versions={p:importlib.metadata.version(p) for p in meta['environment']['packages']}
    if versions!=meta['environment']['packages']:raise ValueError('Versi library berbeda dari ekspor; jangan ganti versi otomatis')
    loaded=joblib.load(io.BytesIO(model_bytes))
    model=session[bindings['model']]
    if model.booster_.model_to_string()!=loaded.booster_.model_to_string():
        raise ValueError('Estimator sesi berbeda dari artefak; jangan training ulang')
    if model.get_params()!=loaded.get_params() or model.classes_.tolist()!=loaded.classes_.tolist():
        raise ValueError('Parameter/kelas model sesi berbeda dari artefak')
    features=meta['features_order']
    arrays={key:session[bindings[key]] for key in ('X_train','X_test','y_train','y_test')}
    for split in ('train','test'):
        x,y=arrays['X_'+split],arrays['y_'+split]
        if not isinstance(x,pd.DataFrame) or list(x.columns)!=features:
            raise ValueError('Gunakan X asli enam kolom dalam urutan ekspor')
        if x.dtypes.astype(str).to_dict()!=meta['feature_dtypes']:raise ValueError('Dtype X berbeda')
        if not x.index.is_unique:raise ValueError('Indeks X tidak unik; perlu lineage eksplisit')
        if len(x)!=len(y):raise ValueError('Jumlah X/y berbeda')
        if isinstance(y,pd.Series) and not y.index.equals(x.index):raise ValueError('Indeks X/y tidak selaras')
        if not np.isfinite(x.to_numpy(dtype=float)).all():raise ValueError('X nonfinite')
        if (x['bi_jangka_waktu']==300).any():raise ValueError('Split ini berbeda dari eksklusi tenor 300 ekspor')
        if not set(np.asarray(y).tolist())<={0,1}:raise ValueError('Label harus 0/1')

    def scalar(value):
        if pd.isna(value):return None
        if hasattr(value,'isoformat'):return value.isoformat()
        if hasattr(value,'item'):return value.item()
        return value

    def split_payload(x,y):
        return dict(columns=list(x.columns),dtypes=x.dtypes.astype(str).to_dict(),
                    index=[scalar(i) for i in x.index],index_is_excel_row=False,
                    features=[[scalar(v) for v in row] for row in x.itertuples(index=False,name=None)],
                    labels=[scalar(v) for v in np.asarray(y)])

    def canonical_bytes(value):
        return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()

    train=split_payload(arrays['X_train'],arrays['y_train'])
    test=split_payload(arrays['X_test'],arrays['y_test'])
    xt=arrays['X_test'];labels=model.predict(xt,validate_features=True)
    positive_index=model.classes_.tolist().index(meta['positive_class'])
    scores=model.predict_proba(xt,validate_features=True)[:,positive_index]
    test['predicted_class']=labels.tolist();test['positive_class_score']=scores.tolist()
    metrics=dict(Accuracy=accuracy_score(arrays['y_test'],labels),
                 Precision=precision_score(arrays['y_test'],labels,zero_division=0),
                 Recall=recall_score(arrays['y_test'],labels,zero_division=0),
                 F1=f1_score(arrays['y_test'],labels,zero_division=0),
                 ROC_AUC=roc_auc_score(arrays['y_test'],scores) if len(set(np.asarray(arrays['y_test'])))==2 else None)
    original_hashes={}
    for split in ('train','test'):
        # Jika tersedia, pilih fungsi HASH ASLI ekspor dengan signature (X,y).
        # Jangan membuat hash pengganti lalu mengaku cocok dengan metadata lama.
        observed=session[original_hash_name](arrays['X_'+split],arrays['y_'+split]) if original_hash_name else None
        original_hashes[split]=dict(declared=meta['data'][split+'_sha256'],observed=observed,
                                    verified=observed==meta['data'][split+'_sha256'] if observed else None)

    examples=[]
    if raw_frame_name:
        raw=session[raw_frame_name]
        columns=('bi_jangka_waktu','jml_pinjaman','bi_suku_bunga','tgl_realisasi','tgl_jatuh_tempo')
        if not raw.index.is_unique or not all(c in raw.columns for c in columns):
            raise ValueError('Frame raw historis harus berindeks unik dan memiliki lima kolom sumber')
        for index in xt.index[:8]:
            row=raw.loc[index];expected=xt.loc[index]
            if not all(float(row[r])==float(expected[f]) for r,f in
                       (('bi_jangka_waktu','bi_jangka_waktu'),('jml_pinjaman','jml_pinjaman'),('bi_suku_bunga','bi_margin'))):
                raise ValueError('Raw/X tidak selaras pada fitur dasar; jangan menggeser baris')
            sample=xt.loc[[index]]
            examples.append(dict(source_kind='historical',session_index=scalar(index),
                source_excel_row=scalar(row['source_row_number']) if 'source_row_number' in raw.columns else None,
                raw={c:scalar(row[c]) for c in columns},
                expected_features={c:scalar(expected[c]) for c in features},
                expected_class=int(model.predict(sample,validate_features=True)[0]),
                expected_positive_score=float(model.predict_proba(sample,validate_features=True)[0,positive_index])))

    manifest=dict(schema='bmt-model-evidence-v1',model_sha256=sha,
        model_session_matches_export=True,training_exclusion='bi_jangka_waktu == 300',
        training_ranges={c:dict(min=scalar(arrays['X_train'][c].min()),max=scalar(arrays['X_train'][c].max())) for c in features},
        train_records=len(arrays['X_train']),test_records=len(xt),
        counts_match_metadata=len(arrays['X_train'])==meta['data']['train_records'] and len(xt)==meta['data']['test_records'],
        label_alignment={split:'index_checked' if isinstance(arrays['y_'+split],pd.Series) else 'positional_only'
                         for split in ('train','test')},
        original_split_hashes=original_hashes,
        metrics=metrics,confusion_matrix=confusion_matrix(arrays['y_test'],labels,labels=[0,1]).tolist(),
        metrics_match_metadata={k:bool(np.isclose(v,meta['validation']['test_metrics'][k],rtol=1e-12,atol=1e-12)) if v is not None else False for k,v in metrics.items()},
        raw_parity_examples_present=bool(examples),raw_preprocessing_not_recreated=True,
        index_overlap_count=len(set(arrays['X_train'].index)&set(xt.index)),
        index_overlap_is_not_entity_leakage_proof=True,python=platform.python_version(),
        packages=versions,
        hash_protocol='sha256(JSON UTF-8, sort_keys=True, separators comma/colon, ensure_ascii=False); new protocol, not assumed original')
    contents={'train.json':canonical_bytes(train),'test.json':canonical_bytes(test),'parity_examples.json':canonical_bytes(examples)}
    manifest['files_sha256']={name:hashlib.sha256(content).hexdigest() for name,content in contents.items()}
    destination=folder/'evidence_additional.zip'
    if destination.exists():raise FileExistsError('Arsip bukti sudah ada; pilih lokasi privat baru, jangan ditimpa')
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,content in contents.items():archive.writestr(name,content)
        archive.writestr('manifest.json',canonical_bytes(manifest))
    print('Bukti privat diekspor; tidak ada training atau split ulang. Model SHA cocok.')
    print('Kecocokan metrik:',manifest['metrics_match_metadata'])
    print('Hash split lama terverifikasi:',{k:v['verified'] for k,v in original_hashes.items()})
    return destination


if __name__=='__main__':
    # Pilih nama variabel ASLI dari sesi yang sama; tidak diasumsikan dari seed.
    bindings={key:input(f'Nama variabel sesi untuk {key}: ').strip()
              for key in ('model','X_train','X_test','y_train','y_test')}
    artifact_dir=input('Folder privat berisi model dan metadata ekspor asli: ').strip()
    raw_name=input('Nama frame raw historis yang indeksnya selaras dengan X (kosong jika tidak ada): ').strip() or None
    hash_name=input('Nama fungsi hash ASLI ekspor (X,y), kosong jika tidak tersedia: ').strip() or None
    archive=export_evidence(globals(),artifact_dir,bindings,raw_frame_name=raw_name,original_hash_name=hash_name)
    from google.colab import files
    files.download(str(archive))
