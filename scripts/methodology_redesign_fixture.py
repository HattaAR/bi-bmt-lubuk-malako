"""Original-app methodology fixture, test-only writes and integrity baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/methodology-redesign'
SECRET=ROOT/'tests/.methodology-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action!='prepare':return base.serve() if action=='serve' else base.finalize()
    base.prepare()
    allowed={'assets/css/methodology.css','assets/css/executive_modern_shell.css','assets/js/motion.js',
             'src/ui/executive/methodology.py','src/services/methodology.py'}
    path=OUTPUT/'integrity-before.json';before=json.loads(path.read_text())
    for name in allowed:before['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui','models'):
        for file in (ROOT/folder).rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts and file.relative_to(ROOT).as_posix() not in allowed:
                before['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    before['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(before))
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8546
    from tests.mysql_support import get_test_connection
    with get_test_connection(database=cfg['database']) as c:
        with c.cursor() as q:
            q.execute('''INSERT INTO dataset_sources(dataset_version_id,source_file_id,source_role,sheet_name)
                SELECT %s,source_file_id,'active_primary','SQLRESULT' FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s LIMIT 1''',(cfg['dataset'],cfg['dataset']))
        c.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    from src.services.methodology import inspect_evidence
    from src.database.history_trends import get_history_trends
    evidence=inspect_evidence();current=get_history_trends()['current']
    (OUTPUT/'evidence-audit.json').write_text(json.dumps(dict(status=evidence['status'],files=evidence['files'],
        scoring_enabled=evidence['scoring_enabled'],current_present=current is not None,
        position_status=current['position_date_status'] if current else None),indent=2))
    print('Methodology fixture ready, test port 8546; evidence inventoried, production read-only.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
