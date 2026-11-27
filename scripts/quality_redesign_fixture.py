"""Synthetic quality redesign fixture; no production writes or auth bypass."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/quality-redesign'
SECRET=ROOT/'tests/.quality-redesign-secret.json'
PORT=8538


def main(action):
    from scripts import home_motion_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    base.main(action)
    if action!='prepare':return
    p=OUTPUT/'integrity-before.json';before=json.loads(p.read_text())
    allowed=['assets/css/home_redesign.css','assets/css/portfolio_quality.css','assets/js/portfolio_quality.js',
             'src/ui/executive/layout.py','src/ui/executive/portfolio_quality.py','pages/executive/quality.py']
    for raw in allowed:before['protected'].pop(str(Path(raw)),None)
    # Existing home rendering/animation helpers remain checked against source-before.
    p.write_text(json.dumps(before))
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=PORT
    from tests.mysql_support import get_test_connection
    with get_test_connection(database=cfg['database']) as c:
        with c.cursor() as q:
            for row,original,outstanding,overdue in [(2,1000000000,980000000,4000000),(3,20000000,12000000,7000000),(4,8000000,5000000,1000000),(5,9000000,3000000,2000000)]:
                q.execute('UPDATE fact_pembiayaan_aktif SET original_principal=%s,outstanding_principal=%s,overdue_principal=%s WHERE dataset_version_id=%s AND source_row_number=%s',(original,outstanding,overdue,cfg['dataset'],row))
        c.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print(f'Quality fixture prepared on port {PORT}; includes tiny categories, zero and empty intersections.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','serve','finalize'))
    p.add_argument('--review',action='store_true',help='Fresh final review fixture on 8539; preserves original evidence.')
    args=p.parse_args()
    if args.review:OUTPUT=OUTPUT/'quality-review';SECRET=ROOT/'tests/.quality-review-secret.json';PORT=8539
    main(args.action)
