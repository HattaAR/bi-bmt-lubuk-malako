"""Isolated actual-app fixture; no authentication bypass or production writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/role-structure'
SECRET=ROOT/'tests/.role-refactor-secret.json'

def prepare():
    from scripts import admin_upload_fixture as base
    from tests.production_digest import digest
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    OUTPUT.mkdir(parents=True,exist_ok=True)
    if SECRET.exists() or (OUTPUT/'fixture.json').exists():raise ValueError('Refuse to overwrite fixture')
    protected=[ROOT/'dev.cmd',*list((ROOT/'assets').rglob('*')),*list((ROOT/'src/database').glob('*.py')),*list((ROOT/'src/services').glob('*.py')),*list((ROOT/'src/etl').glob('*.py')),*list((ROOT/'data/raw').rglob('*'))]
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file() and '__pycache__' not in p.parts}
    (OUTPUT/'integrity-before.json').write_text(json.dumps(dict(production_digest=digest(),protected=hashes)))
    source={str(p.relative_to(ROOT)):p.read_text(encoding='utf-8-sig') for folder in ('pages','src/ui') for p in (ROOT/folder).rglob('*.py')}
    source['app.py']=(ROOT/'app.py').read_text(encoding='utf-8-sig')
    (OUTPUT/'source-before.json').write_text(json.dumps(source))
    base.OUTPUT=OUTPUT;base.SECRET=SECRET;base.prepare()
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8534
    factory=lambda:get_test_connection(database=cfg['database'])
    fixture=SimpleNamespace(factory=factory,actor=cfg['user_id'])
    cfg.update(ActiveKPIMySQLTests.portfolio(fixture,[('L','1000','900','0',0,0),('KL','500','350','20',0,1),('D','250','120','0',1,0),('M','800','600','90',1,1)]))
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Original source/protected baseline and fresh fixture prepared; credentials private.')

def serve():
    from scripts import admin_upload_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET;base.serve()

def finalize(*,authorized_protected=None):
    from tests.production_digest import digest
    from tests.mysql_support import get_test_connection,test_database_name
    before=json.loads((OUTPUT/'integrity-before.json').read_text())
    hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in before['protected']}
    expected=dict(before['protected'])
    expected.update(authorized_protected or {})
    checks=dict(production_unchanged=digest()==before['production_digest'],protected_unchanged=hashes==expected)
    cfg=json.loads((OUTPUT/'fixture.json').read_text());name=test_database_name(cfg['database'])
    if SECRET.exists():
        private=json.loads(SECRET.read_text())
        for p in OUTPUT.rglob('*'):
            if p.suffix in ('.json','.txt','.log'):
                content=p.read_text(encoding='utf-8',errors='replace')
                assert not any(private[k] in content for k in private),'Private fixture string in evidence'
        with get_test_connection(database=name) as c:
            with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0 WHERE user_id IN (%s,%s)',(cfg['user_id'],cfg['executive_id']))
            c.commit()
        SECRET.unlink()
    checks['private_file_absent']=not SECRET.exists()
    (OUTPUT/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    assert all(checks.values()),'Integrity mismatch'
    print('Production/protected hashes unchanged; fixture credentials retired and removed.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','finalize'))
    globals()[parser.parse_args().action]()
