"""Verify protected fingerprints and retire this task's synthetic credentials."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from tests.production_digest import digest
    from tests.mysql_support import get_test_connection,test_database_name
    from src.database.connection import get_connection
    output=ROOT/'docs/screenshots/admin-history'
    baseline=json.loads((output/'integrity-before.json').read_text())
    with get_connection() as c:
        with c.cursor() as q:
            q.execute('SELECT DATABASE() AS name')
            if q.fetchone()['name']!='bi_bmt':raise ValueError('Production read target mismatch')
    sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
    current=dict(production_digest=digest(),raw={p:sha(p) for p in baseline['raw']},protected={p:sha(p) for p in baseline['protected']})
    matches={k:current[k]==baseline[k] for k in baseline}
    (output/'integrity-after.json').write_text(json.dumps(dict(**current,matches=matches),indent=2))
    cfg=json.loads((output/'fixture.json').read_text())
    name=test_database_name(cfg['database'])
    secret=ROOT/'tests/.admin-history-secret.json'
    if secret.exists():
        values=json.loads(secret.read_text())
        # Scan only evidence text, never print the private strings or portfolio.
        for path in output.rglob('*'):
            if path.suffix in ('.json','.txt','.log','.md','.html','.js'):
                content=path.read_text(encoding='utf-8',errors='replace')
                if any(values[k] in content for k in values):raise ValueError('Private fixture string found in evidence')
        with get_test_connection(database=name) as c:
            with c.cursor() as q:
                q.execute('UPDATE app_users SET is_active=0 WHERE user_id IN (%s,%s)',(cfg['admin_id'],cfg['executive_id']))
            c.commit()
        secret.unlink()
    with get_test_connection(database=name) as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active=1 AND user_id IN (%s,%s)',(cfg['admin_id'],cfg['executive_id']))
            retired=q.fetchone()['n']==0
    summary=dict(fingerprints=matches,fixture_users_retired=retired,private_file_absent=not secret.exists())
    (output/'cleanup.json').write_text(json.dumps(summary,indent=2))
    if not all(matches.values()) or not retired:raise AssertionError('Integrity/cleanup did not pass')
    print('Production 14-table digest, seven raw files and protected files unchanged. Synthetic users retired; private credentials removed.')


if __name__=='__main__':main()
