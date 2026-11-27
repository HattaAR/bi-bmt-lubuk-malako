"""Isolated original-app Marketing fixture with integrity baseline; no production writes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/marketing-redesign'
SECRET=ROOT/'tests/.marketing-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action!='prepare':return base.serve() if action=='serve' else base.finalize()
    base.prepare()
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    allowed={'assets/css/marketing.css','assets/css/executive_modern_shell.css','assets/js/motion.js',
             'assets/js/marketing.js','pages/executive/marketing.py','src/ui/executive/marketing.py'}
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8542
    factory=lambda:get_test_connection(database=cfg['database'])
    amounts=[('L',100000000,0),('KL',20000000,200000),('L',80000000,0),
             ('L',300000000,0),('M',15000000,900000),('D',30000000,400000),
             ('L',70000000,0),('L',60000000,0),('L',40000000,0),('L',0,0),('L',50000000,0)]
    cfg.update(ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[
        (code,str(outstanding+1000000),str(outstanding),str(arrears),i%2,i%2)
        for i,(code,outstanding,arrears) in enumerate(amounts)]))
    with factory() as c:
        with c.cursor() as q:
            for i in range(2):
                q.execute('UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s',('Marketing '+chr(65+i),cfg['marketing'][i]))
                q.execute('UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s',(('Pertanian','Perdagangan')[i],cfg['sectors'][i]))
            for i,name in enumerate(('Marketing C','Petugas pembiayaan wilayah dengan nama panjang untuk pemeriksaan keterbacaan','Marketing Outstanding Nol','UNKNOWN')):
                q.execute('INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name,mapping_status) VALUES(%s,%s,%s,%s)',
                          (cfg['reference'],str(i+2),name,'unmapped' if name=='UNKNOWN' else 'mapped'))
                cfg['marketing'].append(q.lastrowid)
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(cfg['dataset'],))
            cfg['facts']=[r['active_fact_id'] for r in q.fetchall()]
            for fact,m in zip(cfg['facts'],[0,0,0,1,1,2,2,3,3,4,5]):
                q.execute('UPDATE fact_pembiayaan_aktif SET marketing_id=%s WHERE active_fact_id=%s',(cfg['marketing'][m],fact))
        c.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Marketing fixture prepared on test port 8542; secrets kept private.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
