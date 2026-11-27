"""Isolated actual-app home redesign fixture, preserving production fingerprints."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/home-redesign'
SECRET=ROOT/'tests/.home-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action=='prepare':
        # Decoder evidence may already exist; the base only refuses fixture overwrite.
        base.prepare()
        p=OUTPUT/'integrity-before.json';before=json.loads(p.read_text())
        for path in ('assets/js/motion.js',):before['protected'].pop(str(Path(path)),None)
        for folder in ('src/auth','pages','src/ui'):
            for file in (ROOT/folder).rglob('*.py'):
                if file.as_posix().endswith(('pages/executive/home.py','src/ui/executive/home.py')):continue
                before['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
        before['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
        p.write_text(json.dumps(before))
        cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8536
        (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
        from tests.mysql_support import get_test_connection
        with get_test_connection(database=cfg['database']) as c:
            with c.cursor() as q:
                q.execute('UPDATE fact_pembiayaan_aktif SET original_principal=original_principal*1000000,outstanding_principal=outstanding_principal*1000000,overdue_principal=overdue_principal*1000000')
            c.commit()
        print('Independent home fixture prepared on port 8536; credentials private.')
    elif action=='serve':base.serve()
    else:base.finalize()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','serve','finalize'))
    main(p.parse_args().action)
