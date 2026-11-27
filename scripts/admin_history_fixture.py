"""Dedicated synthetic metadata fixture. Serves real app.py without auth bypass."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-history'
SECRET=ROOT/'tests/.admin-history-secret.json'


def prepare():
    from tests.mysql_support import create_test_database,get_test_connection
    from tests.upload_history_fixture import populate
    if SECRET.exists() or (OUTPUT/'fixture.json').exists():raise SystemExit('Refuse to overwrite fixture')
    name='bi_bmt_test_admin_history_'+uuid.uuid4().hex[:24]
    create_test_database(name)
    data=populate(lambda:get_test_connection(database=name))
    keys=('username','password','executive_username','executive_password')
    SECRET.write_text(json.dumps({k:data.pop(k) for k in keys}),encoding='utf-8')
    (OUTPUT/'fixture.json').write_text(json.dumps(dict(database=name,port=8532,**data)),encoding='utf-8')
    print('Dedicated synthetic history database prepared; credentials private.')


def serve():
    from tests.mysql_support import test_database_name,get_test_connection
    data=json.loads((OUTPUT/'fixture.json').read_text())
    name=test_database_name(data['database'])
    with get_test_connection(database=name):pass
    os.environ['DB_NAME']=name
    os.chdir(ROOT)
    from streamlit.web.server.server import Server
    from streamlit.runtime.runtime import Runtime
    from streamlit.web import cli
    from scripts.run_dashboard import command_args
    holder={};original=Server.__init__;done=threading.Event()
    def init(self,*a,**k):original(self,*a,**k);holder['server']=self
    Server.__init__=init
    stop=OUTPUT/'server.stop'
    if stop.exists():stop.unlink()
    def monitor():
        while not done.wait(.1):
            if stop.exists() and holder.get('server'):
                Runtime.instance()._get_async_objs().eventloop.call_soon_threadsafe(holder['server'].stop)
                return
    threading.Thread(target=monitor,daemon=True).start()
    try:sys.argv=command_args(port=data['port']);cli.main()
    finally:done.set();Server.__init__=original


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','serve'))
    prepare() if parser.parse_args().action=='prepare' else serve()
