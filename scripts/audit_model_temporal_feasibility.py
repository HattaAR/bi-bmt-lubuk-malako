"""Read-only local evidence inventory/date audit. No model load, scoring or DB."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / 'docs/analysis/model-temporal-feasibility'


def audit():
    import pandas as pd
    import xlrd
    from scripts.verify_lightgbm_colab import read_bundle

    seen = {}

    def read(relative):
        data = (ROOT / relative).read_bytes()
        seen[relative] = hashlib.sha256(data).hexdigest()
        return data

    staged_before = hashlib.sha256(subprocess.check_output(
        ['git', 'diff', '--cached', '--binary'], cwd=ROOT)).hexdigest()
    metadata = json.loads(read('models/lightgbm_6fitur/metadata_model.json'))
    model_hash = hashlib.sha256(read('models/lightgbm_6fitur/lightgbm_6fitur.joblib')).hexdigest()
    assert model_hash == metadata['model_sha256']
    evidence = read('models/lightgbm_6fitur/evidence/evidence_additional.zip')
    assert hashlib.sha256(evidence).hexdigest() == 'b9364ad7451b20ed6fc896f549a626aa89280a73fa5d2616a1aa8cdc87a71ac7'
    bundle = read_bundle(evidence, expected_model_sha=model_hash)

    # Reuse the already-proven local source -> experiment membership alignment.
    # Never rerun training, split reconstruction, feature parity or predictions.
    proof = json.loads(read('docs/screenshots/model-inference/integration.json'))['local_raw_alignment']
    assert proof['status'] == 'local_raw_alignment_proven'
    assert proof['source_order_preserved'] and proof['split_indices_from_evidence']
    for name in ('train', 'test'):
        assert proof['checks'][name]['original_csv_sha256'] == metadata['data'][name + '_sha256']
        assert proof['checks'][name]['notebook_hash_matches']
        assert proof['checks'][name]['service_preprocessing_hash_matches']
    history_bytes = read('data/raw/historis/SQLRESULT.XLS')
    assert hashlib.sha256(history_bytes).hexdigest() == proof['raw_sha256']
    raw = pd.read_excel(io.BytesIO(history_bytes), sheet_name='SQLRESULT', engine='xlrd')
    assert len(raw) == proof['source_records']
    # This selection maps existing experiment indices to date attributes ONLY.
    # It is not a new training/evaluation population; BI source remains intact.
    dates = raw.loc[raw['bi_jangka_waktu'] != 300,
                    ['tgl_realisasi', 'tgl_jatuh_tempo', 'tgl_akhir_trans']].reset_index(drop=True)
    assert len(dates) == proof['experiment_records']
    for column in dates:
        dates[column] = pd.to_datetime(dates[column], format='mixed', dayfirst=True, errors='raise')
        assert dates[column].notna().all()
    subsets = {}
    for name in ('train', 'test'):
        member = bundle['data'][name + '.json']
        indices = member['index']
        assert len(indices) == len(set(indices)) == proof['checks'][name]['records']
        assert all(type(i) is int and 0 <= i < len(dates) for i in indices)
        subsets[name] = dates.loc[indices]
    train_ids = set(bundle['data']['train.json']['index'])
    test_ids = set(bundle['data']['test.json']['index'])
    assert not train_ids & test_ids and train_ids | test_ids == set(range(len(dates)))

    def date_ranges(frame):
        return {column: {'minimum': frame[column].min().date().isoformat(),
                         'maximum': frame[column].max().date().isoformat()}
                for column in frame}

    date_audit = {name: {'records': len(frame), 'ranges': date_ranges(frame)}
                  for name, frame in subsets.items()}
    train, test = subsets['train'], subsets['test']
    chronology = {}
    for column in dates:
        chronology[column] = {
            'date_intervals_overlap': bool(max(train[column].min(), test[column].min()) <=
                                           min(train[column].max(), test[column].max())),
            'test_after_latest_training_date': int((test[column] > train[column].max()).sum()),
            'test_on_or_before_latest_training_date': int((test[column] <= train[column].max()).sum()),
        }

    # Only workbook metadata is exported; never values, accounts, indices or rows.
    inventory = []
    for path in sorted((ROOT / 'data/raw').rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        content = read(relative)
        book = xlrd.open_workbook(file_contents=content, on_demand=True)
        for sheet in book.sheets():
            headers = {str(sheet.cell_value(0, c)).strip() for c in range(sheet.ncols)}
            inventory.append({
                'file': relative, 'sheet': sheet.name, 'records': sheet.nrows - 1,
                'columns': sheet.ncols,
                'account_field_present': 'no_rekening' in headers,
                'position_date_field_present': bool(headers & {'position_date', 'tanggal_posisi', 'tgl_posisi'}),
                'original_maturity_field_present': bool(headers & {'original_maturity_date', 'tgl_jatuh_tempo_awal'}),
                'revision_marker_field_present': 'rescheduling' in headers,
                'completion_field_present': 'tgl_akhir_trans' in headers,
                'collectibility_field_present': 'kolektibilitas' in headers,
                'principal_arrears_field_present': 'tunggakan_pokok' in headers,
            })
        book.release_resources()

    position = json.loads(read('docs/screenshots/maturity-stage3/production-status.json'))['publication']
    # Saved evidence, not a current database query or a position inferred from dates.
    position_status = {'source': 'saved maturity-stage3 production-status.json (15 November task)',
                       'position_date': position['position_date'],
                       'position_date_status': position['position_date_status'],
                       'current_database_rechecked': False}
    archive_counts = {name: sum(p.is_file() for p in (ROOT / name).rglob('*'))
                      for name in ('data/snapshots', 'data/processed')}
    result = {
        'audit_date': '2026-11-19', 'decision': 'not_feasible_with_available_local_evidence',
        'source_inventory': inventory, 'snapshot_archive_file_counts': archive_counts,
        'last_saved_production_position_evidence': position_status,
        'original_split_protocol': metadata['validation']['split'],
        'original_split_seed': metadata['validation']['seed'],
        'date_ranges_by_existing_split': date_audit, 'chronology_checks': chronology,
        'unused_records_in_original_experiment': len(dates) - len(train_ids | test_ids),
        'raw_historical_records': len(raw),
        'excluded_tenor_300_in_original_experiment': len(raw) - len(dates),
        'experiment_index_is_not_contract_identifier': True,
        'local_alignment_prior_evidence_reused': True,
        'model_loaded': False, 'scoring_executed': False, 'ranking_rerun': False,
        'temporal_validation_executed': False, 'new_cohort_created': False,
        'database_accessed': False, 'training_executed': False,
    }
    unchanged = all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha for name, sha in seen.items())
    staged_same = staged_before == hashlib.sha256(subprocess.check_output(
        ['git', 'diff', '--cached', '--binary'], cwd=ROOT)).hexdigest()
    assert unchanged and staged_same
    result['integrity'] = {'read_files_sha256': seen, 'read_files_unchanged': unchanged,
                           'staging_unchanged': staged_same}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'local-evidence.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: result[k] for k in (
        'decision', 'snapshot_archive_file_counts', 'last_saved_production_position_evidence',
        'date_ranges_by_existing_split', 'chronology_checks', 'unused_records_in_original_experiment')}, indent=2))
    print('PASS: aggregate local evidence audit; inputs and staging unchanged; no model/DB/validation.')


if __name__ == '__main__':
    if Path(sys.prefix).resolve() not in {
        (ROOT / 'venv/lightgbm_6fitur_audit').resolve(),
        (ROOT / 'venv/lightgbm_6fitur_integration').resolve(),
    }:
        raise ValueError('Use an existing audit/integration environment')
    audit()
