"""Dedicated actual-app monitoring fixture; preserves source and production hashes."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/monitoring-redesign'
SECRET=ROOT/'tests/.monitoring-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action!='prepare':
        return base.serve() if action=='serve' else base.finalize()
    base.prepare()
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    allowed={'assets/css/monitoring.css','assets/css/executive_modern_shell.css',
             'assets/css/portfolio_quality.css','assets/js/motion.js','assets/js/monitor_table.js',
             'pages/executive/monitoring.py','src/ui/executive/monitoring.py'}
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8540
    factory=lambda:get_test_connection(database=cfg['database'])
    fixture=SimpleNamespace(factory=factory,actor=cfg['user_id'])
    cfg.update(ActiveKPIMySQLTests.portfolio(fixture,[
        (('L','KL','D','M')[i%4],'100000000',str(90000000-i*1000000),str((i%5)*1000000),i%2,(i//2)%2)
        for i in range(23)]))
    with factory() as connection:
        with connection.cursor() as cursor:
            for year in (2023,2024,2025,2026,2027):
                value=date(year,1,1)
                cursor.execute('INSERT IGNORE INTO dim_tanggal VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',
                    (year*10000+101,value,1,1,'Synthetic',1,year,value.isoweekday()))
            cursor.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(cfg['dataset'],))
            for i,row in enumerate(cursor.fetchall()):
                cursor.execute('UPDATE fact_pembiayaan_aktif SET realization_date_key=%s,maturity_date_key=%s WHERE active_fact_id=%s',
                    (20240101,[20250101,20270101,20260101,None,20230101][i%5],row['active_fact_id']))
        connection.commit()
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Monitoring fixture prepared on port 8540; synthetic contracts/dates, private credentials.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
