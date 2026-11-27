"""Independent summary fixture: real app, real browser session middleware."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/portfolio-summary'
SECRET=ROOT/'tests/.portfolio-summary-secret.json'


def base():
    from scripts import model_ui_fixture as fixture
    fixture.OUT=OUT;fixture.SECRET=SECRET
    return fixture


def factory():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUT/'fixture.json').read_text())
    return lambda:get_test_connection(database=test_database_name(cfg['database']))


def scenario(name):
    from tests.test_active_kpis import ActiveKPIMySQLTests
    cfg=json.loads((OUT/'fixture.json').read_text());connect=factory()
    rows={'normal':[('L','100000000','90000000','0',0,0),('L','100000000','80000000','10000000',0,1),
        ('KL','100000000','70000000','0',1,0),('M','100000000','60000000','30000000',1,1),
        ('D','100000000','50000000','10000000',0,0),('M','100000000','40000000','20000000',1,0)],
        'zero':[('KL','100','0','0',0,0)],'unknown':[('OTHER','100','50','0',0,0)],'empty':[]}
    if name not in {*rows,'no_publication'}:raise ValueError('Unknown synthetic scenario')
    if name=='no_publication':
        with connect() as c:
            with c.cursor() as q:q.execute("DELETE FROM current_publications WHERE dataset_kind='active'")
            c.commit()
        return
    cfg.update(ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=connect,actor=cfg['user_id']),rows[name]))
    with connect() as c:
        with c.cursor() as q:
            q.execute('UPDATE dataset_versions SET report_name=%s WHERE dataset_version_id=%s',('Laporan Portofolio Sintetis',cfg['dataset']))
            for i,identifier in enumerate(cfg['marketing']):
                q.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',('Marketing Sintetis '+chr(65+i),identifier))
            for i,identifier in enumerate(cfg['sectors']):
                q.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',('Sektor Sintetis '+chr(65+i),identifier))
        c.commit()
    (OUT/'fixture.json').write_text(json.dumps(cfg))


def prepare():
    base().prepare()
    cfg=json.loads((OUT/'fixture.json').read_text())
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));cfg['port']=s.getsockname()[1]
    (OUT/'fixture.json').write_text(json.dumps(cfg));scenario('normal')
    print('Summary fixture ready on isolated database/port; secrets not printed.')


def serve():
    cfg=json.loads((OUT/'fixture.json').read_text())
    from tests.mysql_support import test_database_name
    os.environ['DB_NAME']=test_database_name(cfg['database'])
    os.environ['BI_BMT_MODEL_UI_ENABLED']='0'
    from scripts.run_dashboard import create_app,launch_options
    app=create_app(port=cfg['port']);app.run(config=launch_options(port=cfg['port']))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize','normal','zero','unknown','empty','no_publication'))
    action=p.parse_args().action
    if action=='prepare':prepare()
    elif action=='serve':serve()
    elif action=='finalize':base().finalize()
    else:scenario(action)
