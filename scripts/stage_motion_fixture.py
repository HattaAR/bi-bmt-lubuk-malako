"""Four revised pages, existing synthetic fixture/data, official launcher only."""
import sys,json,os,socket,hashlib,subprocess,threading,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/four-page-motion'
SECRET=ROOT/'tests/.four-page-motion-secret.json'


def base():
    from scripts import model_ui_fixture as b
    b.OUT=OUT/'browser';b.SECRET=SECRET
    return b


def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'browser/fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))


def prepare():
    if (OUT/'integrity-before.json').exists():raise ValueError('Refuse original baseline overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    from scripts.model_ui_fixture import production_fingerprint
    paths=[ROOT/p for p in ('dev.cmd','scripts/run_dashboard.py','.env','requirements.txt','.gitignore','app.py')]
    paths += [p for folder in ('data/raw','models/lightgbm_6fitur','requirements','src/database','src/auth','src/etl','src/services') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    (OUT/'integrity-before.json').write_text(json.dumps(dict(production=production_fingerprint(),
        files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        staged_diff=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode())))
    before=OUT/'before-code';before.mkdir()
    for name in ('assets/js/motion.js','assets/css/motion.css'):(before/Path(name).name).write_bytes((ROOT/name).read_bytes())
    base().prepare();cfg=json.loads((OUT/'browser/fixture.json').read_text());cfg['unknown_publication']=cfg['publication']
    from tests.maturity_support import install_fixture
    from tests.test_active_kpis import ActiveKPIMySQLTests
    class Holder:portfolio=ActiveKPIMySQLTests.portfolio
    h=Holder();h.factory=factory();h.actor=cfg['user_id'];h.db_name=cfg['database']
    cfg.update(install_fixture(h))
    with h.factory() as c:
        with c.cursor() as q:
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(cfg['dataset'],))
            cfg['facts']=[r['active_fact_id'] for r in q.fetchall()]
            for i,identifier in enumerate(cfg['facts']):
                q.execute('UPDATE fact_pembiayaan_aktif SET original_principal=%s,recorded_tenor=%s,installment_unit_code=%s WHERE active_fact_id=%s',
                    (('5000000','10000000','50000000','50000000.01')[i%4],12 if i%2 else 18,'B' if i%3 else 'M',identifier))
        c.commit()
    with socket.socket() as s:s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    (OUT/'browser/fixture.json').write_text(json.dumps(cfg))
    print('Four-page motion synthetic fixture prepared; original baseline saved, credentials private.')


def serve():
    from tests.mysql_support import test_database_name
    cfg=json.loads((OUT/'browser/fixture.json').read_text());os.environ['DB_NAME']=test_database_name(cfg['database'])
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
    from tests.mysql_support import get_test_connection,test_database_name
    original=json.loads((OUT/'integrity-before.json').read_text())
    cfg=json.loads((OUT/'browser/fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM app_users WHERE user_id IN (%s,%s,%s) AND (is_active<>0 OR password_hash IS NOT NULL)',(cfg['user_id'],cfg['executive_id'],cfg['second_id']))
            browser_accounts_retired=q.fetchone()['n']==0
    retired=[]
    for path in (ROOT/'docs/screenshots/portfolio-summary').glob('four-page-motion*.json'):
        report=json.loads(path.read_text())
        for name in report.get('own_test_accounts_retired_in',[]):
            with get_test_connection(database=test_database_name(name)) as c:
                with c.cursor() as q:
                    q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                    assert q.fetchone()['n']==0
            retired.append(name)
    checks=dict(production_unchanged=production_fingerprint()==original['production'],
        protected_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in original['files'].items()),
        staging_unchanged=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode()==original['staged_diff'],
        secret_removed=not SECRET.exists(),protected_files=len(original['files']),
        browser_accounts_retired=browser_accounts_retired,unit_test_databases_retired=len(set(retired)))
    (OUT/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    assert all(checks.values());print('Original integrity baseline matches; synthetic browser accounts retired and secret removed.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'));globals()[p.parse_args().action]()
