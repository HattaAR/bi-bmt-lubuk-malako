"""Isolated actual-app concentration fixture; never writes to bi_bmt."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/concentration-redesign'
SECRET=ROOT/'tests/.concentration-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action!='prepare':
        return base.serve() if action=='serve' else base.finalize()
    base.prepare()
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    allowed={'assets/css/concentration.css','assets/css/executive_modern_shell.css',
             'assets/js/motion.js','assets/js/concentration.js',
             'pages/executive/concentration.py','src/ui/executive/concentration.py'}
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8541
    factory=lambda:get_test_connection(database=cfg['database'])
    cfg.update(ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[
        (('L','KL','D','M')[i%4],'100000000',str(v),str(i*10000),i%2,i%2)
        for i,v in enumerate([300000000,180000000,120000000,80000000,30000000,10000000,1000000,1000,0,5000000,10000000,10000000])]))
    with factory() as connection:
        with connection.cursor() as q:
            for i,name in enumerate(('Pertanian / Perkebunan','Perdagangan')):
                q.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',(name,cfg['sectors'][i]))
                q.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',('Petugas '+chr(65+i),cfg['marketing'][i]))
            for i,name in enumerate(('Jasa dan kegiatan usaha lainnya dengan nama kelompok panjang','Usaha mikro','Kelompok bernilai nol','UNKNOWN')):
                q.execute('INSERT INTO dim_sektor(reference_dataset_version_id,sector_code,sector_name,mapping_status) VALUES(%s,%s,%s,%s)',
                          (cfg['reference'],str(i+2),name,'unmapped' if name=='UNKNOWN' else 'mapped'))
                cfg['sectors'].append(q.lastrowid)
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(cfg['dataset'],))
            for i,row in enumerate(q.fetchall()):
                sector=[0,1,0,1,2,2,3,3,4,5,0,1][i]
                q.execute('UPDATE fact_pembiayaan_aktif SET sector_id=%s WHERE active_fact_id=%s',(cfg['sectors'][sector],row['active_fact_id']))
        connection.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Dedicated concentration fixture prepared; port 8541, credentials private.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
