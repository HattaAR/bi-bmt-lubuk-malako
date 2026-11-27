"""Synthetic Marketing stage five; original launcher, guarded test-only writes."""
import sys,json,hashlib,subprocess,socket,argparse,os,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/marketing-stage5';SECRET=ROOT/'tests/.marketing-stage5-secret.json'

def base():
    from scripts import model_ui_fixture as b
    b.OUT=OUT/'browser';b.SECRET=SECRET
    return b

def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'browser/fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))

def prepare():
    if (OUT/'integrity-before.json').exists():raise ValueError('Refuse baseline overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    from scripts.model_ui_fixture import production_fingerprint
    paths=[ROOT/p for p in ('dev.cmd','scripts/run_dashboard.py','.env','requirements.txt','.gitignore','app.py',
        'assets/js/motion.js','assets/css/motion.css','src/ui/executive/motion.py')]
    for folder in ('data/raw','models/lightgbm_6fitur','requirements','src/database','src/services','src/auth'):
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p!=ROOT/'src/auth/actions.py')
    for name in ('portfolio_summary','maturity','concentration_analysis','monitoring','detail_simulation'):
        paths.append(ROOT/f'src/ui/executive/{name}.py')
    for name in ('home','quality','maturity','concentration','monitoring','simulation'):
        paths.append(ROOT/f'pages/executive/{name}.py')
    (OUT/'integrity-before.json').write_text(json.dumps(dict(production=production_fingerprint(),
        files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        staged_diff=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode())))
    base().prepare();cfg=json.loads((OUT/'browser/fixture.json').read_text());cfg['old_publication']=cfg['publication']
    from tests.test_active_kpis import ActiveKPIMySQLTests
    from tests.marketing_stage5_support import install_fixture
    class Holder:portfolio=ActiveKPIMySQLTests.portfolio
    h=Holder();h.factory=factory();h.actor=cfg['user_id'];cfg.update(install_fixture(h))
    with socket.socket() as s:s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    (OUT/'browser/fixture.json').write_text(json.dumps(cfg))
    print('Stage-five fixture prepared; production baseline saved; credentials private.')

def pointer(current=True):
    cfg=json.loads((OUT/'browser/fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'] if current else cfg['old_publication'],))
        c.commit()

def serve():
    from tests.mysql_support import test_database_name
    cfg=json.loads((OUT/'browser/fixture.json').read_text());os.environ['DB_NAME']=test_database_name(cfg['database']);os.environ['BI_BMT_MODEL_UI_ENABLED']='0'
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
    before=json.loads((OUT/'integrity-before.json').read_text())
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'browser/fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM app_users WHERE user_id IN (%s,%s,%s) AND (is_active<>0 OR password_hash IS NOT NULL)',(cfg['user_id'],cfg['executive_id'],cfg['second_id']))
            assert q.fetchone()['n']==0
    names=set()
    for path in (ROOT/'docs/screenshots/portfolio-summary').glob('marketing-stage5-*.json'):
        names.update(json.loads(path.read_text()).get('own_test_accounts_retired_in',[]))
    for name in names:
        with get_test_connection(database=test_database_name(name)) as c:
            with c.cursor() as q:
                q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                assert q.fetchone()['n']==0
    checks=dict(production_unchanged=production_fingerprint()==before['production'],
        protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==v for n,v in before['files'].items()),
        staging_unchanged=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode()==before['staged_diff'],
        secret_removed=not SECRET.exists(),protected_files=len(before['files']),
        browser_accounts_retired=True,unit_test_databases_retired=len(names))
    (OUT/'integrity-after.json').write_text(json.dumps(checks,indent=2));assert all(checks.values())
    print('Original integrity matches; synthetic browser accounts retired; secret removed.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'));globals()[p.parse_args().action]()
