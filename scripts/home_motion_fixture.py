"""Fresh synthetic fixture for Beranda motion; never production writes."""
import argparse
import json
from pathlib import Path
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/home-motion'
SECRET=ROOT/'tests/.home-motion-secret.json'


def main(action):
    from scripts import home_redesign_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    base.main(action)
    if action!='prepare':return
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8537
    from tests.mysql_support import get_test_connection
    with get_test_connection(database=cfg['database']) as c:
        with c.cursor() as q:
            q.execute('INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name) VALUES(%s,%s,%s)',(cfg['reference'],'ZERO','Tanpa outstanding'))
            cfg['zero_marketing']=q.lastrowid
            q.execute('INSERT INTO dim_sektor(reference_dataset_version_id,sector_code,sector_name) VALUES(%s,%s,%s)',(cfg['reference'],'ZERO','Tanpa outstanding'))
            cfg['zero_sector']=q.lastrowid
            q.execute('INSERT INTO dim_rekening(source_system_code,account_number,public_code) VALUES(%s,%s,%s)',('TEST',uuid.uuid4().hex,uuid.uuid4().hex))
            account=q.lastrowid
            q.execute('SELECT collectibility_id,source_file_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s LIMIT 1',(cfg['dataset'],))
            source=q.fetchone()
            q.execute('INSERT INTO fact_pembiayaan_aktif(dataset_version_id,account_id,marketing_id,sector_id,collectibility_id,original_principal,outstanding_principal,overdue_principal,model_input_status,source_file_id,source_sheet,source_row_number) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(cfg['dataset'],account,cfg['zero_marketing'],cfg['zero_sector'],source['collectibility_id'],100,0,0,'ineligible',source['source_file_id'],'SQLRESULT',99))
        c.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Motion fixture includes zero-outstanding and empty intersections; port 8537.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','serve','finalize'))
    main(p.parse_args().action)
