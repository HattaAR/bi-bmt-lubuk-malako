"""Synthetic-only real launcher fixture; no authentication or data reader bypass."""
import argparse,hashlib,json,os,socket,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/maturity-stage3/browser'
SECRET=ROOT/'tests/.maturity-stage3-secret.json'


def base():
    from scripts import model_ui_fixture as b
    b.OUT=OUT;b.SECRET=SECRET
    return b


def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))


def prepare():
    # Reuse original fixture grain/lookup and create another wholly fictional publication.
    base().prepare();cfg=json.loads((OUT/'fixture.json').read_text())
    cfg['unknown_publication']=cfg['publication']
    from tests.maturity_support import install_fixture
    from tests.test_active_kpis import ActiveKPIMySQLTests
    class Holder:
        portfolio=ActiveKPIMySQLTests.portfolio
    h=Holder();h.factory=factory();h.actor=cfg['user_id'];h.db_name=cfg['database']
    cfg.update(install_fixture(h))
    with socket.socket() as s:s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    (OUT/'fixture.json').write_text(json.dumps(cfg))
    print('Maturity fixture prepared; separate synthetic DB/port, credentials private.')


def pointer(confirmed=True):
    cfg=json.loads((OUT/'fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(cfg['publication'] if confirmed else cfg['unknown_publication'],))
        c.commit()


def serve():
    from tests.mysql_support import test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text());os.environ['DB_NAME']=test_database_name(cfg['database'])
    os.environ['BI_BMT_MODEL_UI_ENABLED']='0'
    from scripts.run_dashboard import create_app,launch_options
    create_app(port=cfg['port']).run(config=launch_options(port=cfg['port']))


def finalize():
    base().finalize()
    from scripts.model_ui_fixture import production_fingerprint
    baseline=json.loads((OUT.parent/'integrity-before.json').read_text())
    checks=dict(production_unchanged=production_fingerprint()==baseline['production'],
        protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in baseline['files'].items()),
        secret_removed=not SECRET.exists(),protected_files=len(baseline['files']),
        staging_unchanged=subprocess.check_output(['git','diff','--cached','--binary'],cwd=ROOT).decode()==baseline['staged_diff'])
    from tests.mysql_support import get_test_connection,test_database_name
    names=set()
    for path in (ROOT/'docs/screenshots/portfolio-summary').glob('maturity-stage3-*.json'):
        names.update(json.loads(path.read_text()).get('own_test_accounts_retired_in',[]))
    for name in names:
        with get_test_connection(database=test_database_name(name)) as c:
            with c.cursor() as q:
                q.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                assert q.fetchone()['n']==0,'Temporary unit-test account not retired'
            c.rollback()
    checks['unit_test_databases_retained']=len(names);checks['unit_test_accounts_retired']=True
    (OUT.parent/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    assert all(checks[k] for k in ('production_unchanged','protected_unchanged','secret_removed','staging_unchanged','unit_test_accounts_retired'))
    print('Initial baseline matches; synthetic browser accounts retired, private secret removed.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'))
    action=p.parse_args().action
    if action=='prepare':prepare()
    elif action=='serve':serve()
    else:finalize()
