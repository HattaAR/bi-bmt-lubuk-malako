"""Dedicated history fixture, actual app.py and task-only cleanup."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-history-redesign'
SECRET=ROOT/'tests/.admin-history-redesign-secret.json'
ALLOWED={'src/ui/admin/history.py','src/ui/admin/upload.py','assets/css/admin_history.css','assets/css/admin_upload_redesign.css'}


def fixture():
    from scripts import admin_history_fixture as base
    base.OUTPUT,base.SECRET=OUTPUT,SECRET
    return base


def hashes():
    files=[ROOT/'dev.cmd',ROOT/'app.py',ROOT/'.gitignore']
    files += [p for folder in ('assets','src','pages','data/raw') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def prepare():
    from tests.production_digest import digest
    OUTPUT.mkdir(parents=True,exist_ok=True)
    if (OUTPUT/'integrity-before.json').exists():raise ValueError('Refuse to overwrite baseline')
    (OUTPUT/'integrity-before.json').write_text(json.dumps(dict(production=digest(),protected=hashes())))
    fixture().prepare()
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8548
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('History redesign fixture ready on test port 8548; credentials private.')


def finalize():
    from tests.production_digest import digest
    from tests.mysql_support import get_test_connection,test_database_name
    before=json.loads((OUTPUT/'integrity-before.json').read_text());after=hashes()
    changed={p for p,h in before['protected'].items() if after.get(p)!=h}
    assert changed<=ALLOWED,'Unexpected protected modification'
    added=set(after)-set(before['protected'])
    assert added<={'assets/css/admin_modern_shell.css'},'Unexpected new application source'
    assert digest()==before['production'],'Production fingerprint changed'
    with socket.socket() as c:assert c.connect_ex(('127.0.0.1',8548))!=0,'Task server must be stopped first'
    cfg=json.loads((OUTPUT/'fixture.json').read_text())
    if SECRET.exists():
        private=json.loads(SECRET.read_text())
        for path in OUTPUT.rglob('*'):
            if path.suffix in ('.json','.txt','.log'):
                body=path.read_text(encoding='utf-8-sig',errors='replace')
                assert not any(v in body for v in private.values()),'Private value in evidence'
        with get_test_connection(database=test_database_name(cfg['database'])) as c:
            with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0 WHERE user_id IN (%s,%s)',(cfg['admin_id'],cfg['executive_id']))
            c.commit()
        SECRET.unlink()
    with get_test_connection(database=test_database_name(cfg['database'])) as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active=1 AND user_id IN (%s,%s)',(cfg['admin_id'],cfg['executive_id']))
            assert q.fetchone()['n']==0,'Fixture account still active'
    report=dict(production_unchanged=True,raw_and_other_protected_unchanged=True,authorized_changes=sorted(changed),authorized_additions=sorted(added),task_port_closed=True,secret_removed=not SECRET.exists(),synthetic_users_retired=True)
    (OUTPUT/'integrity-after.json').write_text(json.dumps(report,indent=2))
    print('Production/raw/protected baseline preserved; fixture accounts retired, secret removed, task port closed.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'))
    action=p.parse_args().action
    fixture().serve() if action=='serve' else globals()[action]()
