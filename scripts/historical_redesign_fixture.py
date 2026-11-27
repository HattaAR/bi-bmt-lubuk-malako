"""Dedicated historical redesign fixture and integrity baseline, real app.py."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/historical-redesign'
SECRET=ROOT/'tests/.historical-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action!='prepare':return base.serve() if action=='serve' else base.finalize()
    base.prepare()
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    allowed={'assets/css/historical.css','assets/css/executive_modern_shell.css','assets/js/motion.js',
             'pages/executive/historical.py','src/ui/executive/historical.py','src/ui/executive/motion.py','src/ui/executive/home.py'}
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection
    from tests.historical_redesign_data import publish_fixture
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8543
    cfg.update(publish_fixture(lambda:get_test_connection(database=cfg['database']),cfg['user_id']))
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    from src.database.historical_analysis import get_historical_summary
    production=get_historical_summary()
    (OUTPUT/'production-status.json').write_text(json.dumps(dict(status=production['status'],published=production['publication'] is not None)))
    print('Synthetic historical snapshot ready on test port 8543. Production checked read-only; secrets private.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
