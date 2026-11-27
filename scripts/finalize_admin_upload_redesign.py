"""Verify the task baseline and retire only this fixture's synthetic accounts."""
import ast
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.admin_upload_redesign_fixture import OUTPUT,SECRET,base


def widget_keys(source):
    return {kw.value.value for node in ast.walk(ast.parse(source)) if isinstance(node,ast.Call)
            for kw in node.keywords if kw.arg=='key' and isinstance(kw.value,ast.Constant)
            and isinstance(kw.value.value,str)}


if __name__=='__main__':
    before=json.loads((OUTPUT/'source-before.json').read_text())
    changed=[relative for relative,source in before.items()
             if (ROOT/relative).read_text(encoding='utf-8-sig')!=source]
    assert [Path(p).as_posix() for p in changed]==['src/ui/admin/upload.py'], 'Unexpected application source change'
    current=(ROOT/changed[0]).read_text(encoding='utf-8-sig')
    assert widget_keys(before[changed[0]])<=widget_keys(current), 'Existing widget key removed'
    final=json.loads((OUTPUT/'final/finish.json').read_text())
    for relative,expected in final['source_hashes'].items():
        assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()==expected,'Source changed after final browser verification'
    maintained=['scripts/admin_upload_redesign_fixture.py','scripts/check_admin_upload_redesign.py',
                'scripts/run_admin_upload_redesign_tests.py','scripts/finalize_admin_upload_redesign.py',
                'assets/css/admin_upload_redesign.css']
    for relative in maintained:
        assert subprocess.run(['git','check-ignore','-q',relative],cwd=ROOT).returncode==1,'Maintained code ignored'
    for path in (SECRET,OUTPUT/'fixture.json'):
        assert subprocess.run(['git','check-ignore','-q',str(path.relative_to(ROOT))],cwd=ROOT).returncode==0,'Private/config evidence not ignored'
    with socket.socket() as connection:
        assert connection.connect_ex(('127.0.0.1',8547))!=0,'Stop only the verified task server before finalizing'
    base().finalize()
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUTPUT/'fixture.json').read_text())
    with get_test_connection(database=test_database_name(cfg['database'])) as connection:
        with connection.cursor() as query:
            query.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active=1')
            assert query.fetchone()['n']==0,'Synthetic account remains active'
    report=dict(source_changes=changed,existing_widget_keys_preserved=True,other_pages_auth_services_unchanged=True,
                browser_matches_final_source=True,maintained_code_not_ignored=True,private_config_ignored=True,
                task_port_closed=True,synthetic_accounts_inactive=True,secret_removed=not SECRET.exists())
    (OUTPUT/'final-contracts.json').write_text(json.dumps(report,indent=2))
    print('Final source/key/ignore contracts passed; task port closed; synthetic accounts inactive and secret removed.')
