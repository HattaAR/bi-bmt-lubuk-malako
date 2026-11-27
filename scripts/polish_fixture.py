"""Dedicated synthetic workspace-polish fixture; no production writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/ui-polish'
SECRET=ROOT/'tests/.ui-polish-secret.json'

def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action=='prepare':
        base.prepare()
        before=json.loads((OUTPUT/'integrity-before.json').read_text())
        editable={str(p.relative_to(ROOT)) for p in (ROOT/'assets/css').glob('*.css') if p.name not in ('login.css','motion.css')}
        before['protected']={p:v for p,v in before['protected'].items() if p not in editable}
        for p in [ROOT/'app.py',*list((ROOT/'src/auth').glob('*.py')),*list((ROOT/'assets/js').glob('*.js'))]:
            before['protected'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
        (OUTPUT/'integrity-before.json').write_text(json.dumps(before))
        cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8535
        (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
        from tests.mysql_support import get_test_connection
        with get_test_connection(database=cfg['database']) as c:
            with c.cursor() as q:q.execute('UPDATE fact_pembiayaan_aktif SET original_principal=original_principal*1000000,outstanding_principal=outstanding_principal*1000000,overdue_principal=overdue_principal*1000000')
            c.commit()
        snapshots=OUTPUT/'css-before';snapshots.mkdir()
        for p in (ROOT/'assets/css').glob('*.css'):(snapshots/p.name).write_bytes(p.read_bytes())
        print('Fresh polish fixture on test port 8535; protected scope excludes authorized CSS changes only.')
    elif action=='serve':base.serve()
    else:base.finalize()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','serve','finalize'))
    main(p.parse_args().action)
