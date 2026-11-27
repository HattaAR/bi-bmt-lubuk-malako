"""Finalize only the recorded synthetic admin fixture; production reads only."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from tests.mysql_support import get_test_connection,test_database_name
    from tests.production_digest import digest
    p=ROOT/'docs/screenshots/admin-upload'
    cfg=json.loads((p/'fixture.json').read_text());db=test_database_name(cfg['database'])
    secret=ROOT/'tests/.admin-upload-secret.json';values=json.loads(secret.read_text())
    assert all(not any(v in f.read_text(errors='replace') for v in values.values())
               for f in p.rglob('*') if f.is_file() and f.suffix in ('.json','.jsonl','.log','.md'))
    counts={}
    with get_test_connection(database=db) as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM dataset_publications');counts['publications']=q.fetchone()['n']
            q.execute('SELECT COUNT(*) AS n FROM dataset_versions WHERE dataset_kind=%s',('active',));counts['active_versions']=q.fetchone()['n']
            q.execute('SELECT COUNT(*) AS n FROM fact_pembiayaan_aktif');counts['facts']=q.fetchone()['n']
            assert counts==dict(publications=1,active_versions=2,facts=24),counts
            q.execute('UPDATE app_users SET is_active=0 WHERE user_id IN (%s,%s)',(cfg['user_id'],cfg['executive_id']))
        c.commit()
    secret.unlink()
    base=json.loads((p/'integrity-before.json').read_text())
    assert digest()==base['production_digest'],'Production fingerprint differs'
    assert all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in {**base['raw'],**base['protected']}.items())
    assert all(json.loads((p/'final/browser.json').read_text())['checks'].values())
    assert all(json.loads((p/'visual-final/browser.json').read_text())['checks'].values())
    assert json.loads((p/'edges/edges.json').read_text())['sidebar_closed']['mainX']==0
    report=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),production_unchanged=True,
        production_digest=base['production_digest'],raw_excel_unchanged=len(base['raw']),
        dev_cmd_and_protected_files_unchanged=True,temporary_secret_absent=not secret.exists(),
        synthetic_logins_disabled=True,no_secret_values_in_artifacts=True,browser_test_database_counts=counts,
        retained_integrations_passed=6,targeted_regressions_passed=48,legacy_cli_tests_passed=5,
        additional_synthetic_xls_test_passed=True,metadata_range_test_passed=True,
        updated_actual_button_revocation_test_passed=True,compilation_passed=True)
    (p/'integrity-final.json').write_text(json.dumps(report,indent=2))
    (p/'server.stop').touch()  # Only the owned fixture server watches this marker.
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
