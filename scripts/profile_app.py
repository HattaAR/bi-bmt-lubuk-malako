"""Diagnostic launcher: real app.py, thread-local timings, test DB required.

No auth patches, SQL arguments, file contents, usernames or secrets are recorded.
Use identical profiling for before/after runs. Does not modify production code.
"""
import json,os,sys,time,threading
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
original=None
lock=threading.Lock()
active=threading.local()
output=None

def trace(frame,event,arg):
    # Thread-local profiler, no cProfile/sys.monitoring slot collision on Python
    # 3.13 during concurrent Streamlit dialog/app reruns. Never inspect locals.
    if not getattr(active,'recording',False):return
    code=frame.f_code;path=code.co_filename.replace('\\','/')
    if not any(t in path for t in ('/src/','/pages/','/app.py','pymysql','dotenv','pathlib','components/v2','/ssl.py')):return
    identifier=id(frame)
    if event=='call':active.frames[identifier]=(time.perf_counter(),path,code.co_name)
    elif event=='return' and identifier in active.frames:
        start,path,name=active.frames.pop(identifier);key=(path.split('TA BI web/')[-1],name)
        entry=active.entries.setdefault(key,dict(file=key[0],function=name,calls=0,total_ms=0))
        entry['calls']+=1;entry['total_ms']+=(time.perf_counter()-start)*1000

def traced(self,*args,**kwargs):
    if getattr(active,'recording',False):return original(self,*args,**kwargs)
    active.recording=True;active.frames={};active.entries={};start=time.perf_counter()
    try:return original(self,*args,**kwargs)
    finally:
        active.recording=False;elapsed=(time.perf_counter()-start)*1000;entries=list(active.entries.values())
        for entry in entries:entry['total_ms']=round(entry['total_ms'],3)
        with lock:
            with (output/'server-profile.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps(dict(at=time.time(),elapsed_ms=round(elapsed,3),entries=entries))+'\n')

def main():
    global original,output
    sys.path.insert(0,str(ROOT))
    from tests.mysql_support import get_test_connection,test_database_name
    try:
        database=test_database_name(os.getenv('DB_NAME',''))
    except ValueError:
        raise SystemExit('Explicit valid test DB required') from None
    try:
        with get_test_connection(database=database):
            pass  # SELECT DATABASE() verifies the actual target before profiling.
    except Exception:
        raise SystemExit('Test DB unavailable; profiling was not enabled') from None
    from streamlit.runtime.scriptrunner.script_runner import ScriptRunner
    from streamlit.web import cli
    output=ROOT/'docs/screenshots/interaction-performance'/os.environ.get('BI_BMT_PROFILE_PHASE','before')
    output.mkdir(parents=True,exist_ok=True)
    (output/'launcher.json').write_text(json.dumps({'started_at':time.time(),'database_is_test':True}))
    original=ScriptRunner._run_script
    previous_profile,previous_argv=threading.getprofile(),sys.argv
    try:
        ScriptRunner._run_script=traced
        threading.setprofile(trace)
        sys.argv=['streamlit','run',str(ROOT/'app.py'),'--server.port','8522','--server.address','127.0.0.1','--server.headless','true']
        cli.main()
    finally:
        ScriptRunner._run_script=original
        threading.setprofile(previous_profile)
        sys.argv=previous_argv


if __name__=='__main__':
    main()
