"""Isolated real-app fixture; never reuses production accounts or portfolio rows."""
import argparse,hashlib,json,os,socket,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/monitoring-stage2/browser'
SECRET=ROOT/'tests/.monitoring-stage2-secret.json'


def base():
    from scripts import model_ui_fixture as f
    f.OUT=OUT;f.SECRET=SECRET
    return f


def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))


def prepare():
    base().prepare()
    cfg=json.loads((OUT/'fixture.json').read_text())
    with socket.socket() as s:s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    from src.database.installment_schema import apply_installment_schema
    with factory()() as c:
        apply_installment_schema(c)
        with c.cursor() as q:
            for i,fact in enumerate(cfg['facts']):
                q.execute('UPDATE fact_pembiayaan_aktif SET source_installment_principal=%s,installment_unit_code=%s,overdue_principal=%s WHERE active_fact_id=%s',
                    ([1500.25,0,None][i%3],['B','M','X'][i%3],0 if i in (4,5) else 10000,fact))
        c.commit()
    (OUT/'fixture.json').write_text(json.dumps(cfg))
    print('Stage-two fixture prepared; separate DB/port and private credentials.')


def serve():
    cfg=json.loads((OUT/'fixture.json').read_text())
    from tests.mysql_support import test_database_name
    os.environ['DB_NAME']=test_database_name(cfg['database'])
    os.environ['BI_BMT_MODEL_UI_ENABLED']='0'
    from src.auth import actions
    def forbidden(*a,**kw):
        (OUT/'unexpected-model-call').write_text('Operational detail called model service')
        raise AssertionError('Model must not run in operational detail')
    actions.analyze_monitoring_model=forbidden
    from scripts.run_dashboard import create_app,launch_options
    create_app(port=cfg['port']).run(config=launch_options(port=cfg['port']))


def finalize():
    # The first baseline precedes all stage-two changes; never replace it.
    before=json.loads((OUT.parent/'integrity-before.json').read_text())
    base().finalize()
    from scripts.model_ui_fixture import production_fingerprint
    checks=dict(production_unchanged=production_fingerprint()==before['production'],
        protected_file_count=len(before['files']),
        protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in before['files'].items()),
        private_secret_removed=not SECRET.exists())
    cfg=json.loads((OUT/'fixture.json').read_text())
    with factory()() as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM app_users WHERE user_id IN (%s,%s,%s) AND (is_active<>0 OR password_hash IS NOT NULL)',
                      (cfg['user_id'],cfg['executive_id'],cfg['second_id']))
            checks['temporary_accounts_retired']=q.fetchone()['n']==0
        c.rollback()
    (OUT.parent/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    assert all(checks[k] for k in ('production_unchanged','protected_unchanged','private_secret_removed','temporary_accounts_retired')), 'Stage-two integrity mismatch'
    print('Initial stage-two baseline matches; temporary credentials/accounts retired.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'))
    action=p.parse_args().action
    if action=='prepare':prepare()
    elif action=='serve':serve()
    else:finalize()
