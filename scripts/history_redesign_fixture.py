"""Original-app history redesign fixture, read-only production baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/history-redesign'
SECRET=ROOT/'tests/.history-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action=='finalize':
        from tests.mysql_support import get_test_connection
        cfg=json.loads((OUTPUT/'empty/fixture.json').read_text())
        with get_test_connection(database=cfg['database']) as c:
            with c.cursor() as q:q.execute('UPDATE app_users SET is_active=0 WHERE user_id IN (%s,%s)',(cfg['user_id'],cfg['executive_id']))
            c.commit()
        return base.finalize()
    if action in ('serve','serve-empty'):
        if action=='serve-empty':base.OUTPUT=OUTPUT/'empty'
        return base.serve()
    base.prepare()
    allowed={'assets/css/history_trends.css','assets/css/executive_modern_shell.css',
             'assets/js/motion.js','pages/executive/history_trends.py',
             'src/ui/executive/history_trends.py','src/database/history_trends.py'}
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection,create_test_database
    from src.database.history_trends import get_history_trends
    import uuid
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8545
    with get_test_connection(database=cfg['database']) as c:
        with c.cursor() as q:
            q.execute('UPDATE dataset_versions SET report_name=%s WHERE dataset_version_id=%s',('Laporan aktif — posisi belum dikonfirmasi',cfg['dataset']))
            q.execute('''INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name)
                SELECT %s,source_file_id,'active_primary','SQLRESULT' FROM fact_pembiayaan_aktif
                WHERE dataset_version_id=%s LIMIT 1''',(cfg['dataset'],cfg['dataset']))
            q.execute("INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,mapping_version,validation_rule_version,status) VALUES('active','Kandidat siap — bukan laporan posisi','v1','v1','v1','ready')")
            q.execute('SELECT user_id,username,display_name,password_hash,is_active FROM app_users WHERE user_id IN (%s,%s)',(cfg['user_id'],cfg['executive_id']))
            actors=q.fetchall()
        c.commit()
    empty='bi_bmt_test_history_empty_'+uuid.uuid4().hex[:20];create_test_database(empty)
    with get_test_connection(database=empty) as c:
        with c.cursor() as q:
            for a in actors:
                q.execute('INSERT INTO app_users(user_id,username,display_name,password_hash,is_active) VALUES(%s,%s,%s,%s,%s)',tuple(a.values()))
                q.execute('INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)',(a['user_id'],'admin' if a['user_id']==cfg['user_id'] else 'executive'))
        c.commit()
    cfg['empty_database']=empty;(OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    (OUTPUT/'empty').mkdir();(OUTPUT/'empty/fixture.json').write_text(json.dumps({**cfg,'database':empty}))
    production=get_history_trends()
    (OUTPUT/'production-status.json').write_text(json.dumps(dict(published_reports=len(production['reports']),
        current_present=production['current'] is not None,readiness=production['readiness']),default=str,indent=2))
    print('History fixture ready on port 8545; synthetic accounts private, production read-only.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','serve-empty','finalize'))
    main(parser.parse_args().action)
