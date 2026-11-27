"""Test-only display diagnosis. Does not patch app sources or authentication."""
import argparse
import functools
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/display-diagnosis'
SECRET=ROOT/'tests/.interaction-browser-secret.json'


def prepare():
    """One new synthetic fixture, unchanged between animation conditions."""
    if SECRET.exists():raise SystemExit('Existing browser secret will not be overwritten')
    os.environ['BI_BMT_TEST_DB']='bi_bmt_test_display'
    from tests import test_active_kpis as fixtures,test_auth_mysql as users
    fixtures.ActiveKPIMySQLTests.setUpClass()
    fixture=fixtures.ActiveKPIMySQLTests()
    rows=[(('L','KL','D','M')[i%4],str(1000000+i*10000),str(800000+i*9000),
           str(1000+i*100 if i%7==0 else 0),i%2,(i//2)%2) for i in range(427)]
    stored=fixture.portfolio(rows)
    user,username,password=users.AuthMySQLTests.user(fixture,('executive',))
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT/'fixture.json').write_text(json.dumps(dict(database=fixture.db_name,publication=stored['publication'],contracts=427,user_id=user)))
    SECRET.write_text(json.dumps(dict(username=username,password=password)))
    print('One new synthetic 427-contract fixture prepared; credentials not printed.')


def serve(mode):
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUTPUT/'fixture.json').read_text())
    os.environ['DB_NAME']=test_database_name(cfg['database'])
    with get_test_connection(database=cfg['database']):pass
    import pymysql.cursors
    from src.database import connection
    from src.ui.shared import assets
    from streamlit.runtime.scriptrunner.script_runner import ScriptRunner
    from streamlit.web import cli
    import streamlit as st
    state=threading.local()
    path=OUTPUT/(mode+'-server.jsonl')
    if path.exists():raise SystemExit('Refuse to overwrite prior diagnosis')
    def now():return time.time_ns()/1000000
    def record(kind,**details):
        run=getattr(state,'run',None)
        if run is not None:run['events'].append(dict(kind=kind,at=now(),**details))
    original_run=ScriptRunner._run_script
    original_enqueue=ScriptRunner._enqueue_forward_msg
    original_new=connection._new_connection
    original_dataframe=st.dataframe
    methods={name:getattr(pymysql.cursors.Cursor,name) for name in ('execute','fetchall','fetchone')}
    def tracked_run(self,*args,**kwargs):
        if getattr(state,'run',None) is not None:return original_run(self,*args,**kwargs)
        state.run={'started':now(),'events':[],'asset_cache_before':assets._bytes.cache_info()._asdict()}
        try:return original_run(self,*args,**kwargs)
        finally:
            row=state.run;row['ended']=now();row['asset_cache_after']=assets._bytes.cache_info()._asdict()
            state.run=None
            with path.open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
    def tracked_enqueue(self,msg):
        kind=msg.WhichOneof('type')
        element=None
        if kind=='delta' and msg.delta.WhichOneof('type')=='new_element':element=msg.delta.new_element.WhichOneof('type')
        record('enqueue',message_type=kind,element=element,bytes=msg.ByteSize())
        return original_enqueue(self,msg)
    def tracked_new(*args,**kwargs):
        start=now()
        try:return original_new(*args,**kwargs)
        finally:record('connection',started=start,duration=now()-start)
    def tracked_dataframe(*args,**kwargs):
        start=now()
        try:return original_dataframe(*args,**kwargs)
        finally:record('dataframe',started=start,duration=now()-start)
    def tracked(name):
        original=methods[name]
        @functools.wraps(original)
        def call(cursor,*args,**kwargs):
            start=now();details={}
            if name=='execute':
                query=args[0] if args else kwargs.get('query','')
                query=query.decode(errors='replace') if isinstance(query,bytes) else str(query)
                details={'verb':(query.split() or [''])[0].upper(),
                         'signature':hashlib.sha256(query.encode()).hexdigest()[:16],
                         'auth':any(table in query for table in ('app_users','app_user_roles'))}
                cursor._bmt_diag_select=details['verb']=='SELECT'
            else:details['select']=getattr(cursor,'_bmt_diag_select',False)
            try:return original(cursor,*args,**kwargs)
            finally:record(name,started=start,duration=now()-start,**details)
        return call
    ScriptRunner._run_script=tracked_run
    ScriptRunner._enqueue_forward_msg=tracked_enqueue
    connection._new_connection=tracked_new
    st.dataframe=tracked_dataframe
    for name in methods:setattr(pymysql.cursors.Cursor,name,tracked(name))
    # This launcher is the only entry point for instrumentation. app.py does
    # not import it. SQL arguments, values, identities and secrets are omitted.
    previous=sys.argv
    try:
        sys.argv=['streamlit','run',str(ROOT/'app.py'),'--server.port','8522','--server.address','127.0.0.1','--server.headless','true']
        cli.main()
    finally:
        sys.argv=previous
        ScriptRunner._run_script=original_run
        ScriptRunner._enqueue_forward_msg=original_enqueue
        connection._new_connection=original_new
        st.dataframe=original_dataframe
        for name,method in methods.items():setattr(pymysql.cursors.Cursor,name,method)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','on','off','detail','wire'])
    args=parser.parse_args()
    prepare() if args.action=='prepare' else serve(args.action)
