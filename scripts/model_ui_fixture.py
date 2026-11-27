"""Synthetic DB + official launcher, original auth and browser middleware."""
import argparse
from datetime import date
import hashlib,json,os
from pathlib import Path
import sys,threading,uuid
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/model-ui';SECRET=ROOT/'tests/.model-ui-secret.json'


def production_fingerprint():
    from src.database.connection import get_connection
    import re
    digest=hashlib.sha256()
    with get_connection() as c:
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY')
            q.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
            names=sorted(next(iter(r.values())) for r in q.fetchall())
            for name in names:
                if not re.fullmatch(r'[A-Za-z0-9_]+',name):raise ValueError('Unexpected table name')
                q.execute('SHOW CREATE TABLE '+name);definition=q.fetchone()['Create Table']
                q.execute('SELECT * FROM '+name)
                rows=sorted(json.dumps(r,sort_keys=True,default=str) for r in q.fetchall())
                digest.update((definition+'\n'+'\n'.join(rows)).encode())
        c.rollback()
    return digest.hexdigest()


def prepare():
    from tests.mysql_support import create_test_database,get_test_connection
    from tests.test_auth_mysql import AuthMySQLTests
    from tests.test_active_kpis import ActiveKPIMySQLTests
    if SECRET.exists() or (OUT/'fixture.json').exists():raise ValueError('Refuse fixture overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    paths=[ROOT/'dev.cmd',ROOT/'requirements.txt',ROOT/'.gitignore',ROOT/'.venv/pyvenv.cfg',
        *[p for folder in ('data/raw','models/lightgbm_6fitur') for p in (ROOT/folder).rglob('*') if p.is_file()]]
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if (OUT/'integrity-before.json').exists():
        (OUT/'integrity-first-attempt.json').write_bytes((OUT/'integrity-before.json').read_bytes())
    (OUT/'integrity-before.json').write_text(json.dumps(dict(production=production_fingerprint(),files=hashes)))
    db='bi_bmt_test_model_ui_'+uuid.uuid4().hex[:20];create_test_database(db)
    factory=lambda:get_test_connection(database=db);holder=SimpleNamespace(factory=factory)
    admin,admin_name,admin_pass=AuthMySQLTests.user(holder,('admin',))
    executive,exec_name,exec_pass=AuthMySQLTests.user(holder,('executive',))
    second,second_name,second_pass=AuthMySQLTests.user(holder,('executive',))
    cfg=dict(database=db,user_id=admin,executive_id=executive,second_id=second,port=8563)
    cfg.update(ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=admin),[
        (('L','KL','D','M')[i%4],'12000000',str(9000000-i*100000),'10000',i%2,(i//2)%2) for i in range(23)]))
    with factory() as c:
        with c.cursor() as q:
            for d in (date(2024,1,31),date(2025,1,31)):
                q.execute('INSERT INTO dim_tanggal VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',(int(d.strftime('%Y%m%d')),d,d.day,d.month,'Synthetic',1,d.year,d.isoweekday()))
            q.execute('''UPDATE fact_pembiayaan_aktif SET recorded_tenor=12,recorded_margin=1.25,
                realization_date_key=20240131,maturity_date_key=20250131,contract_duration_days=366,
                model_input_status='not_checked' WHERE dataset_version_id=%s''',(cfg['dataset'],))
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(cfg['dataset'],))
            cfg['facts']=[r['active_fact_id'] for r in q.fetchall()]
            q.execute("UPDATE fact_pembiayaan_aktif SET recorded_margin=NULL WHERE active_fact_id=%s",(cfg['facts'][1],))
            q.execute("UPDATE fact_pembiayaan_aktif SET recorded_margin=7 WHERE active_fact_id=%s",(cfg['facts'][2],))
        c.commit()
    (OUT/'fixture.json').write_text(json.dumps(cfg))
    SECRET.write_text(json.dumps(dict(username=exec_name,password=exec_pass,admin_username=admin_name,
        admin_password=admin_pass,second_username=second_name,second_password=second_pass)))
    print('Synthetic fixture prepared on separate DB/port; credentials not printed.')


def serve():
    from tests.mysql_support import test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text());db=test_database_name(cfg['database'])
    os.environ['DB_NAME']=db;os.environ['BI_BMT_MODEL_UI_DATABASE']=db;os.environ['BI_BMT_MODEL_UI_ENABLED']='1'
    from src.services import model_ui
    from src.services.model_inference import LightGBMInference
    resource=model_ui.engine
    model_ui.engine=lambda:LightGBMInference(error='synthetic_failure') if (OUT/'fault-model').exists() else resource()
    original=LightGBMInference.predict
    def recorded(self,records):
        records=list(records)
        with (OUT/'inference-counts.jsonl').open('a') as log:log.write(json.dumps(dict(records=len(records),dataset=records[0].dataset_id if records else None))+'\n')
        return original(self,records)
    LightGBMInference.predict=recorded
    from scripts.run_dashboard import create_app,launch_options
    import uvicorn
    app=create_app(port=cfg['port']);holder={};init=uvicorn.Server.__init__;done=threading.Event()
    def server_init(self,*a,**kw):init(self,*a,**kw);holder['server']=self
    uvicorn.Server.__init__=server_init
    def stop():
        while not done.wait(.15):
            if (OUT/'server.stop').exists() and holder.get('server'):holder['server'].should_exit=True;return
    threading.Thread(target=stop,daemon=True).start()
    try:app.run(config=launch_options(port=cfg['port']))
    finally:done.set();uvicorn.Server.__init__=init


def finalize():
    from tests.mysql_support import get_test_connection,test_database_name
    before=json.loads((OUT/'integrity-before.json').read_text());cfg=json.loads((OUT/'fixture.json').read_text())
    checks=dict(production_unchanged=production_fingerprint()==before['production'],
        protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in before['files'].items()))
    with get_test_connection(database=test_database_name(cfg['database'])) as c:
        with c.cursor() as q:
            q.execute('UPDATE app_users SET is_active=0,password_hash=NULL WHERE user_id IN (%s,%s,%s)',(cfg['user_id'],cfg['executive_id'],cfg['second_id']))
        c.commit()
    if SECRET.exists():SECRET.unlink()
    for name in ('fault-model','server.stop'):
        if (OUT/name).exists():(OUT/name).unlink()
    checks['secret_removed']=not SECRET.exists()
    (OUT/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    if not all(checks.values()):raise ValueError('Integrity mismatch')
    print('Production/raw unchanged; synthetic accounts retired and credentials removed.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'));globals()[p.parse_args().action]()
