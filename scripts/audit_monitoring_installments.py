"""Read-only source/schema audit. Reports aggregates and row numbers, no accounts."""
import hashlib,json
from collections import Counter
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/monitoring-stage2'


def main():
    from src.etl.validate_active import ACTIVE_FILE,read_xls,money_value
    from src.database.connection import get_connection
    from scripts.model_ui_fixture import production_fingerprint
    OUT.mkdir(parents=True,exist_ok=True)
    baseline=OUT/'integrity-before.json'
    if not baseline.exists():
        paths=[ROOT/'dev.cmd',ROOT/'scripts/run_dashboard.py',ROOT/'.env',ROOT/'requirements.txt',
            *[p for folder in ('data/raw','models/lightgbm_6fitur','requirements') for p in (ROOT/folder).rglob('*') if p.is_file()]]
        baseline.write_text(json.dumps(dict(production=production_fingerprint(),files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})))
    columns={'angsuran_pokok','jml_angsuran_per_bulan','satuan_waktu_angsuran'}
    book,rows=read_xls(ACTIVE_FILE,'SQLRESULT',columns,verbose=False)
    numeric={}
    for key in ('angsuran_pokok','jml_angsuran_per_bulan'):
        counts=Counter()
        for _,raw in rows:
            try:value=money_value(raw[key]);counts['zero' if value==0 else 'positive']+=1
            except ValueError:counts['missing_or_invalid']+=1
        numeric[key]=dict(counts)
    with get_connection() as c:
        with c.cursor() as q:
            q.execute('SELECT DATABASE() AS db,VERSION() AS version');database=q.fetchone()
            assert database['db']=='bi_bmt'
            q.execute("SELECT COLUMN_NAME AS name FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='fact_pembiayaan_aktif'")
            names=[r['name'] for r in q.fetchall()]
        c.rollback()
    report=dict(sheet='SQLRESULT',rows=len(rows),numeric=numeric,
        period_codes=dict(Counter(str(r['satuan_waktu_angsuran'].value).strip() for _,r in rows)),
        installment_column_present='source_installment_principal' in names,mysql_version=database['version'],
        code_mapping_verified=False,note='Kode B/M ditemukan, tetapi codebook/pernyataan resmi pemetaan belum tersedia.')
    (OUT/'source-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':main()
