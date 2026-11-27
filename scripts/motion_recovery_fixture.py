"""Real development launcher with synthetic data and test-only stage timing."""
import argparse
import json
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/motion-recovery'
SECRET=ROOT/'tests/.motion-recovery-secret.json'

def base():
    from scripts import refresh_session_fixture as fixture
    fixture.OUTPUT,fixture.SECRET=OUTPUT,SECRET
    return fixture

def prepare():
    base().prepare()
    path=OUTPUT/'fixture.json';cfg=json.loads(path.read_text());cfg['port']=8550
    path.write_text(json.dumps(cfg))

def renew():
    """New synthetic identity in the existing test DB, never reactivates users."""
    if SECRET.exists():raise ValueError('Refuse to overwrite private credentials')
    from tests.mysql_support import get_test_connection,test_database_name
    from tests.test_auth_mysql import AuthMySQLTests
    from types import SimpleNamespace
    cfg=json.loads((OUTPUT/'fixture.json').read_text());name=test_database_name(cfg['database'])
    fixture=SimpleNamespace(factory=lambda:get_test_connection(database=name))
    identity,username,password=AuthMySQLTests.user(fixture,roles=('executive',))
    cfg['executive_id']=identity
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    SECRET.write_text(json.dumps(dict(executive_username=username,executive_password=password)))
    print('New synthetic test identity created; credentials private.')

def serve():
    from streamlit.watcher.local_sources_watcher import LocalSourcesWatcher
    from src.auth import actions
    path=OUTPUT/'server-timings.jsonl'
    lock=threading.Lock()
    def wrap(owner,name,label):
        original=getattr(owner,name)
        def timed(*args,**kwargs):
            start=time.perf_counter()
            try:return original(*args,**kwargs)
            finally:
                row=dict(stage=label,ms=round((time.perf_counter()-start)*1000,2),epoch=time.time())
                with lock,path.open('a') as f:f.write(json.dumps(row)+'\n')
        setattr(owner,name,timed)
    wrap(LocalSourcesWatcher,'update_watched_modules','module_watcher')
    for name in ('read_concentration','read_executive_kpis'):
        wrap(actions,name,name)
    base().serve()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','renew','serve','finalize'])
    action=p.parse_args().action
    if action=='finalize':
        import hashlib
        allowed=('assets/js/motion.js','assets/js/concentration.js')
        base().base().finalize(authorized_protected={str(Path(n)):hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in allowed})
    else:globals()[action]()
