"""Dedicated real-app simulation fixture and production integrity baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/simulation-redesign'
SECRET=ROOT/'tests/.simulation-redesign-secret.json'


def main(action):
    from scripts import role_refactor_fixture as base
    base.OUTPUT=OUTPUT;base.SECRET=SECRET
    if action=='serve':return base.serve()
    if action=='finalize':
        # Validate the exact, scoped return-context addition without rewriting
        # the original baseline or exempting the rest of Monitoring from checks.
        name='src/ui/executive/monitoring.py'
        source=json.loads((OUTPUT/'source-before.json').read_text())[str(Path(name))]
        addition=("    saved=st.session_state.pop('_simulation_monitor_return',None)\n"
                  "    # A new drilldown clears/changes monitor_detail and supersedes this return.\n"
                  "    if saved and saved.get('monitor_detail')==st.session_state.get('monitor_detail'):\n"
                  "        for key,value in saved.items():st.session_state[key]=value\n")
        expected=source.replace('def initialize():\n','def initialize():\n'+addition,1)
        assert (ROOT/name).read_text(encoding='utf-8-sig')==expected,'Unexpected Monitoring change'
        return base.finalize(authorized_protected={str(Path(name)):hashlib.sha256((ROOT/name).read_bytes()).hexdigest()})
    base.prepare()
    path=OUTPUT/'integrity-before.json';baseline=json.loads(path.read_text())
    allowed={'assets/css/simulation.css','assets/css/executive_modern_shell.css','assets/js/motion.js',
             'pages/executive/simulation.py','src/ui/executive/simulation.py'}
    for name in allowed:baseline['protected'].pop(str(Path(name)),None)
    for folder in ('src/auth','pages','src/ui'):
        for file in (ROOT/folder).rglob('*.py'):
            if file.relative_to(ROOT).as_posix() not in allowed:
                baseline['protected'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
    baseline['protected']['app.py']=hashlib.sha256((ROOT/'app.py').read_bytes()).hexdigest()
    path.write_text(json.dumps(baseline))
    from tests.mysql_support import get_test_connection
    from tests.test_active_kpis import ActiveKPIMySQLTests
    from src.database.simulation import get_simulation_context
    cfg=json.loads((OUTPUT/'fixture.json').read_text());cfg['port']=8544
    factory=lambda:get_test_connection(database=cfg['database'])
    cfg.update(ActiveKPIMySQLTests.portfolio(SimpleNamespace(factory=factory,actor=cfg['user_id']),[
        ('M','1200000.00','1000000.01','20000.00',0,0),('KL','120.00','100.00','10.00',1,0),
        ('L','100.00','0.00','0.00',0,1),('D','1.00','0.02','0.01',1,1),('L','99000000.00','96543210.99','0.00',0,0)]))
    context=get_simulation_context(connection_factory=factory)
    cfg['codes']={str(row['outstanding_principal']):row['financing_code'] for row in context['choices']}
    (OUTPUT/'fixture.json').write_text(json.dumps(cfg))
    print('Simulation fixture ready on test port 8544. Credentials private; no production writes.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve','finalize'))
    main(parser.parse_args().action)
