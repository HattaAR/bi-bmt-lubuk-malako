"""One authorized-version fact only. No Excel, dictionary facts or account numbers."""
import re
from src.database.connection import get_connection
from src.database.active_portfolio import current_active_publication
from src.database.active_review import financing_code
from src.database.active_kpis import _validate_id
from src.services.model_inference import InferenceRecord


def read_model_record(*,detail_code,expected_publication_id,connection_factory=get_connection):
    _validate_id(expected_publication_id)
    if expected_publication_id is None:raise ValueError('Publication is required')
    match=re.fullmatch(r'PB-([0-9]{6,20})-([0-9]{6,20})',detail_code or '')
    if not match:raise ValueError('Invalid internal code')
    dataset,record_id=map(int,match.groups())
    for value in (dataset,record_id):_validate_id(value)
    if detail_code!=financing_code(dataset,record_id):raise ValueError('Invalid internal code')
    conn=connection_factory()
    try:
        conn.rollback()
        with conn.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
            q.execute('START TRANSACTION READ ONLY')
            publication=current_active_publication(q)
            if (not publication or publication['publication_id']!=expected_publication_id
                or publication['dataset_version_id']!=dataset):return None
            q.execute('''SELECT f.active_fact_id,f.dataset_version_id,
                f.recorded_tenor AS bi_jangka_waktu,f.original_principal AS jml_pinjaman,
                f.recorded_margin AS bi_margin,f.model_input_status,
                r.full_date AS tgl_realisasi,t.full_date AS tgl_jatuh_tempo
                FROM fact_pembiayaan_aktif f
                LEFT JOIN dim_tanggal r ON f.realization_date_key=r.date_key
                LEFT JOIN dim_tanggal t ON f.maturity_date_key=t.date_key
                WHERE f.dataset_version_id=%s AND f.active_fact_id=%s''',(dataset,record_id))
            values=q.fetchone()
            if not values:return None
            values.pop('active_fact_id');values.pop('dataset_version_id')
            # Current schema does not store revision history: never infer it.
            return InferenceRecord(record_id,dataset,values,maturity_revision_status='unknown')
    finally:
        try:conn.rollback()
        finally:conn.close()
