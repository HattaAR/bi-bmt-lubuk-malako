"""Actual public Streamlit ASGI launcher, synthetic DB, no login bypass."""
import argparse
import json
from pathlib import Path
import sys
import threading

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/refresh-session'
SECRET=ROOT/'tests/.refresh-session-secret.json'


def base():
    from scripts import role_refactor_fixture as fixture
    fixture.OUTPUT,fixture.SECRET=OUTPUT,SECRET;return fixture


def prepare():
    base().prepare()
    data=json.loads((OUTPUT/'fixture.json').read_text());data['port']=8549
    (OUTPUT/'fixture.json').write_text(json.dumps(data))
    print('New refresh/live-edit fixture prepared; no private values printed.')


def serve():
    import os
    import uvicorn
    from tests.mysql_support import test_database_name
    from scripts.run_dashboard import create_app,launch_options
    data=json.loads((OUTPUT/'fixture.json').read_text());os.environ['DB_NAME']=test_database_name(data['database'])
    app=create_app(port=data['port'],development=True)
    holder={};original_init=uvicorn.Server.__init__
    def server_init(self,*a,**kwargs):original_init(self,*a,**kwargs);holder['server']=self
    uvicorn.Server.__init__=server_init
    done=threading.Event();stop=OUTPUT/'server.stop'
    if stop.exists():stop.unlink()
    def watch():
        while not done.wait(.1):
            if stop.exists() and holder.get('server'):holder['server'].should_exit=True;return
    threading.Thread(target=watch,daemon=True).start()
    try:app.run(config=launch_options(port=data['port'],development=True))
    finally:done.set();uvicorn.Server.__init__=original_init


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=('prepare','serve','finalize'))
    action=p.parse_args().action
    base().finalize() if action=='finalize' else globals()[action]()
