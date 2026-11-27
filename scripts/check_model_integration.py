"""Offline integration evidence: trusted Colab fixture + optional local raw alignment.

Never accesses a database, trains, or predicts on the active portfolio. Local
historical raw is only transformed/hashed, not scored. No source rows are logged.
"""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

from src.services.model_features import FEATURES, DTYPES, feature_frame
from src.services.model_inference import LightGBMInference, InferenceRecord, MODEL_SHA256, DEFAULT_FOLDER
from scripts.verify_lightgbm_colab import read_bundle, frame_from_payload, original_split_hash


def prepare_local_historical(raw):
    """Notebook cells 2–4, source order kept; exclusion only for experiment proof.

    Input comes from first sheet with a single header. Source Excel row = index+2.
    No execution of notebook cells, Colab mounting, training or de-duplication.
    """
    import numpy as np
    import pandas as pd
    dates=('tgl_realisasi','tgl_jatuh_tempo','tgl_akhir_trans')
    numeric=('bi_jangka_waktu','jml_pinjaman','bi_suku_bunga')
    if not raw.index.equals(pd.RangeIndex(len(raw))):
        raise ValueError('Source row order must be an unmodified read_excel RangeIndex')
    frame=raw.loc[:,list(numeric+dates)].copy()
    for name in dates:
        text=frame[name].astype('string').str.strip()
        if (text.str.match(r'^\d{1,2}-[A-Za-z]{3}-[7-9]\d$',na=False).any()
            or text.str.match(r'^\d{1,2}[-/]\d{1,2}[-/]\d{2,4}$',na=False).any()):
            raise ValueError('Ambiguous notebook date representation')
        frame[name+'_dt']=pd.to_datetime(frame[name],format='mixed',dayfirst=True,errors='coerce')
        if frame[name+'_dt'].isna().any():raise ValueError('Missing/invalid notebook date')
    for name in numeric:frame[name]=pd.to_numeric(frame[name],errors='raise')
    if (not np.isfinite(frame[list(numeric)].to_numpy(dtype=float)).all()
        or (frame['bi_jangka_waktu']<=0).any() or (frame['jml_pinjaman']<=0).any()
        or (frame['bi_suku_bunga']<0).any()
        or (frame['tgl_jatuh_tempo_dt']<=frame['tgl_realisasi_dt']).any()
        or (frame['tgl_akhir_trans_dt']<frame['tgl_realisasi_dt']).any()):
        raise ValueError('Invalid notebook source values')
    frame=frame.loc[frame['bi_jangka_waktu']!=300].copy()
    source_rows=[int(i)+2 for i in frame.index]
    frame.reset_index(drop=True,inplace=True)  # exactly the legacy experiment, not ZIP split indices
    frame['target_terlambat']=(frame['tgl_akhir_trans_dt']>frame['tgl_jatuh_tempo_dt']).astype('int64')
    frame['bi_margin']=frame['bi_suku_bunga']
    frame['durasi_kontrak_hari']=(frame['tgl_jatuh_tempo_dt']-frame['tgl_realisasi_dt']).dt.days
    frame['nilai_pinjaman_per_hari_kontrak']=frame['jml_pinjaman']/frame['durasi_kontrak_hari']
    frame['hari_per_unit_tenor']=frame['durasi_kontrak_hari']/frame['bi_jangka_waktu']
    x=frame.loc[:,list(FEATURES)].copy()
    if x.dtypes.astype(str).to_dict()!=DTYPES:raise ValueError('Local source dtype differs from original export')
    # Keep only fields required by the transformer, never account/names.
    source_records=frame.loc[:,list(numeric+dates)].to_dict(orient='records')
    return dict(x=x,y=frame['target_terlambat'].copy(),source_excel_rows=source_rows,raw_records=source_records)


def check_local_alignment(raw_path,bundle,metadata):
    import numpy as np
    import pandas as pd
    content=Path(raw_path).read_bytes()
    import io
    with pd.ExcelFile(io.BytesIO(content),engine='xlrd') as workbook:
        if workbook.sheet_names[0]!='SQLRESULT':raise ValueError('Unexpected first historical sheet')
        raw=pd.read_excel(workbook,sheet_name='SQLRESULT')
    local=prepare_local_historical(raw)
    if len(raw)!=metadata['data']['raw_records'] or len(local['x'])!=metadata['data']['model_records']:
        raise ValueError('Local source record count differs from export')
    checks={};raw_features=feature_frame(local['raw_records'],source_kind='historical')
    for name in ('train','test'):
        evidence_x,evidence_y=frame_from_payload(bundle['data'][name+'.json'],metadata)
        # Select recorded membership and order, NOT a newly generated random split.
        notebook_x=local['x'].loc[evidence_x.index]
        actual_x=raw_features.loc[evidence_x.index]
        actual_y=local['y'].loc[evidence_y.index]
        expected=metadata['data'][name+'_sha256']
        hash_notebook=original_split_hash(notebook_x,actual_y)
        hash_service=original_split_hash(actual_x,actual_y)
        if hash_notebook!=expected or hash_service!=expected:
            raise ValueError('Local raw alignment not proven by original split hash')
        np.testing.assert_array_equal(actual_y,evidence_y)
        np.testing.assert_array_equal(actual_x.to_numpy(),evidence_x.to_numpy())
        checks[name]=dict(records=len(actual_x),original_csv_sha256=hash_service,
                          notebook_hash_matches=True,service_preprocessing_hash_matches=True,
                          feature_max_abs_difference=float(np.abs(actual_x.to_numpy()-evidence_x.to_numpy()).max()),
                          labels_identical=True)
    return dict(status='local_raw_alignment_proven',raw_sha256=hashlib.sha256(content).hexdigest(),
                sheet='SQLRESULT',source_records=len(raw),experiment_records=len(raw_features),
                excluded_tenor_300_for_experiment_only=int((raw['bi_jangka_waktu']==300).sum()),
                source_order_preserved=True,split_indices_from_evidence=True,random_split_recreated=False,
                duplicate_values_retained=True,local_raw_records_scored=0,checks=checks,
                lineage_rule='Original Excel row = original read_excel index + 2; experiment reset only after tenor filter',
                lineage_not_a_contract_identifier=True)


def run():
    import numpy as np
    metadata=json.loads((DEFAULT_FOLDER/'metadata_model.json').read_text())
    bundle=read_bundle((DEFAULT_FOLDER/'evidence/evidence_additional.zip').read_bytes(),expected_model_sha=MODEL_SHA256)
    engine=LightGBMInference.load_default()
    if engine._model is None:raise ValueError('Integration artifact could not be loaded')
    evidence=bundle['data']['test.json'];x,y=frame_from_payload(evidence,metadata)
    scores,labels=engine._scores(x)
    if not np.array_equal(labels,evidence['predicted_class']):raise ValueError('Integration class regression')
    delta=float(np.abs(scores-evidence['positive_class_score']).max())
    if delta>1e-12:raise ValueError('Integration score regression')
    examples=bundle['data']['parity_examples.json'];sample_status={}
    for sample in examples:
        record=InferenceRecord(sample['session_index']+1,9001,sample['raw'],source_kind='historical')
        result=engine.predict([record])[0]
        sample_status[result.status]=sample_status.get(result.status,0)+1
        if result.status=='scored' and (result.predicted_class!=sample['expected_class'] or abs(result.class_1_score-sample['expected_positive_score'])>1e-12):
            raise ValueError('Service raw sample parity regression')
    raw_path=ROOT/'data/raw/historis/SQLRESULT.XLS'
    alignment=check_local_alignment(raw_path,bundle,metadata) if raw_path.is_file() else dict(status='source_not_available')
    # Importing BI and server modules does not create connections or launch app.
    for name in ('streamlit','plotly','openpyxl','pymysql','argon2','dotenv','starlette','uvicorn',
                 'src.database.active_kpis','src.database.historical_analysis','src.services.methodology','scripts.run_dashboard'):
        __import__(name)
    packages={n:importlib.metadata.version(n) for n in metadata['environment']['packages']}
    return dict(status='integration_verified',python_integration=platform.python_version(),
                python_export=metadata['environment']['python'],python_patch_exact=platform.python_version()==metadata['environment']['python'],
                model_packages=packages,streamlit=importlib.metadata.version('streamlit'),
                estimator_regression=dict(records=len(x),class_matches=int(np.equal(labels,evidence['predicted_class']).sum()),score_max_abs_difference=delta),
                raw_colab_samples=8,raw_sample_service_statuses=sample_status,local_raw_alignment=alignment,
                application_modules_imported=True,production_records_scored=0,database_accessed=False,
                training_executed=False,dashboard_scoring_enabled=False)


def main():
    expected=ROOT/'venv/lightgbm_6fitur_integration'
    if Path(sys.prefix).resolve()!=expected.resolve():raise ValueError('Use separate integration environment')
    result=run()
    out=ROOT/'docs/screenshots/model-inference';out.mkdir(parents=True,exist_ok=True)
    (out/'integration.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
