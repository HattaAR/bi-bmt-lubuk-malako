"""Focused, test-only finish-event timing. Never imported by the app."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import time
import diagnose_display_server as base

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/render-fix'


def prepare():
    from tests.mysql_support import get_test_connection,test_database_name
    from tests.test_auth_mysql import AuthMySQLTests
    from types import SimpleNamespace
    if base.SECRET.exists():raise SystemExit('Existing secret must not be overwritten')
    cfg=json.loads((ROOT/'docs/screenshots/display-diagnosis/fixture.json').read_text())
    database=test_database_name(cfg['database'])
    factory=lambda:get_test_connection(database=database)
    with factory() as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM fact_pembiayaan_aktif WHERE dataset_version_id=(SELECT dataset_version_id FROM dataset_publications WHERE publication_id=%s)',(cfg['publication'],))
            assert q.fetchone()['n']==427
    actor,username,password=AuthMySQLTests.user(SimpleNamespace(factory=factory),('executive',))
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT/'fixture.json').write_text(json.dumps(dict(cfg,user_id=actor)))
    base.SECRET.write_text(json.dumps(dict(username=username,password=password)))
    print('Existing 427-contract test snapshot reused; new test login prepared privately.')


def run(phase):
    from streamlit.runtime.app_session import AppSession
    from streamlit.runtime.runtime import Runtime
    from streamlit.runtime.scriptrunner.script_runner import ScriptRunner
    from streamlit.watcher.local_sources_watcher import LocalSourcesWatcher
    from streamlit.web.server.server import Server
    from streamlit.web import cli
    base.OUTPUT=OUTPUT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    log=OUTPUT/(phase+'-finish.jsonl')
    if log.exists():raise SystemExit('Refuse to overwrite prior evidence')
    lock=threading.Lock()
    def now():return time.time_ns()/1000000
    def record(kind,start,**details):
        row=dict(kind=kind,started=start,ended=now(),**details)
        with lock:
            with log.open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
    originals=[]
    server_holder={}
    original_server_init=Server.__init__
    originals.append((Server,'__init__',original_server_init))
    def server_init(self,*a,**k):
        original_server_init(self,*a,**k)
        server_holder['server']=self
    Server.__init__=server_init
    original_cli=cli.main
    if phase in ('after','home-runtime','home-auto'):
        from scripts.run_dashboard import command_args
        def launch():
            sys.argv=command_args(port=8522,development=phase=='home-auto')
            return original_cli()
        cli.main=launch
    def wrap(cls,name,kind,condition=lambda *a,**k:True):
        original=getattr(cls,name);originals.append((cls,name,original))
        def timed(self,*args,**kwargs):
            if not condition(*args,**kwargs):return original(self,*args,**kwargs)
            started=now()
            try:return original(self,*args,**kwargs)
            finally:record(kind,started)
        setattr(cls,name,timed)
    wrap(LocalSourcesWatcher,'update_watched_modules','watch_modules')
    wrap(LocalSourcesWatcher,'update_watched_pages','watch_pages')
    wrap(ScriptRunner,'_on_script_finished','worker_cleanup')
    wrap(AppSession,'_handle_scriptrunner_event_on_event_loop','finish_callback',
         lambda sender,event,*a,**k:event.name.startswith('SCRIPT_STOPPED'))
    original_send=Runtime._send_message
    originals.append((Runtime,'_send_message',original_send))
    def send(self,session,msg):
        kind=msg.WhichOneof('type');started=now()
        result=original_send(self,session,msg)
        if kind in ('script_finished','session_status_changed'):
            record('send_'+kind,started,running=msg.session_status_changed.script_is_running if kind=='session_status_changed' else None)
        return result
    Runtime._send_message=send
    stopped=threading.Event();stop_path=OUTPUT/(phase+'.stop')
    if stop_path.exists():stop_path.unlink()
    (OUTPUT/(phase+'-launcher.json')).write_text(json.dumps(dict(pid=os.getpid(),port=8522,phase=phase)))
    def wait_stop():
        while not stopped.wait(.1):
            if stop_path.exists():
                server=server_holder.get('server')
                if server is not None:
                    Runtime.instance()._get_async_objs().eventloop.call_soon_threadsafe(server.stop)
                    return
    thread=threading.Thread(target=wait_stop,daemon=True);thread.start()
    try:base.serve(phase)
    finally:
        stopped.set()
        cli.main=original_cli
        for cls,name,original in reversed(originals):setattr(cls,name,original)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','before','after','watcher-off','watcher-on-control','baseline-final','home-auto','home-runtime'])
    phase=parser.parse_args().phase
    if phase=='prepare':prepare()
    else:
        if phase=='watcher-off':os.environ['STREAMLIT_SERVER_FILE_WATCHER_TYPE']='none'
        run(phase)
