"""Synthetic stage-four data, official auth/middleware and isolated server lifecycle."""
import argparse,hashlib,json,os,socket,subprocess,sys,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/concentration-stage4/browser'
SECRET=ROOT/'tests/.concentration-stage4-secret.json'


def base():
    from scripts import model_ui_fixture as b
    b.OUT=OUT;b.SECRET=SECRET
    return b


def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))


def prepare():
    base().prepare();cfg=json.loads((OUT/'fixture.json').read_text())
    cfg['old_publication']=cfg['publication']
    from tests.concentration_stage4_support import install_fixture
    from tests.test_active_kpis import ActiveKPIMySQLTests
    class Holder:portfolio=ActiveKPIMySQLTests.portfolio
    h=Holder();h.factory=factory();h.actor=cfg['user_id']
    cfg.update(install_fixture(h))
    with socket.socket() as s:s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    (OUT/'fixture.json').write_text(json.dumps(cfg))
    print('Stage-four fixture ready; separate synthetic DB, private accounts and free port.')


def pointer(current=True):
    cfg=json.loads((OUT/'fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'] if current else cfg['old_publication'],))
        c.commit()


def serve():
    from tests.mysql_support import test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text());os.environ['DB_NAME']=test_database_name(cfg['database'])
    os.environ['BI_BMT_MODEL_UI_ENABLED']='0'
    from scripts.run_dashboard import create_app,launch_options
    import uvicorn
    holder={};init=uvicorn.Server.__init__;done=threading.Event()
    def capture(self,*a,**kw):init(self,*a,**kw);holder['server']=self
    uvicorn.Server.__init__=capture
    def stop():
        while not done.wait(.15):
            if (OUT/'server.stop').exists() and holder.get('server'):holder['server'].should_exit=True;return
    threading.Thread(target=stop,daemon=True).start()
    try:create_app(port=cfg['port']).run(config=launch_options(port=cfg['port']))
    finally:done.set();uvicorn.Server.__init__=init


def finalize():
    base().finalize()
    from scripts.model_ui_fixture import production_fingerprint
    initial=json.loads((OUT.parent/'integrity-before.json').read_text())
    checks=dict(production_unchanged=production_fingerprint()==initial['production'],
        protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in initial['files'].items()),
        protected_files=len(initial['files']),secret_removed=not SECRET.exists(),
        staging_unchanged=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode()==initial['staged_diff'])
    from tests.mysql_support import get_test_connection,test_database_name
    names=set()
    for path in (ROOT/'docs/screenshots/portfolio-summary').glob('concentration-stage4-*.json'):
        names.update(json.loads(path.read_text()).get('own_test_accounts_retired_in',[]))
    for name in names:
        with get_test_connection(database=test_database_name(name)) as c:
            with c.cursor() as q:
                q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                assert q.fetchone()['n']==0
            c.rollback()
    checks['unit_accounts_retired']=True;checks['unit_databases_retained']=len(names)
    (OUT.parent/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    assert all(checks[k] for k in ('production_unchanged','protected_unchanged','secret_removed','staging_unchanged','unit_accounts_retired'))
    print('Original baseline matches; temporary accounts retired and secret removed; DB/evidence retained.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'));globals()[p.parse_args().action]()
