"""Synthetic actual-app fixture for the scoped admin upload redesign."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / 'docs/screenshots/admin-upload-redesign'
SECRET = ROOT / 'tests/.admin-upload-redesign-secret.json'


def base():
    from scripts import role_refactor_fixture as fixture
    fixture.OUTPUT, fixture.SECRET = OUTPUT, SECRET
    return fixture


def prepare():
    base().prepare()
    cfg = json.loads((OUTPUT / 'fixture.json').read_text())
    cfg['port'] = 8547
    (OUTPUT / 'fixture.json').write_text(json.dumps(cfg))
    from tests.test_admin_upload import workbook_bytes
    from tests.synthetic_xls import workbook_bytes as xls_bytes
    from tests.test_active_candidate import active_row
    rows = {k: v.value for k, v in active_row().items()}
    (OUTPUT / 'fixtures/duplikat.xlsx').write_bytes(workbook_bytes(duplicate=True))
    (OUTPUT / 'fixtures/formula.xlsx').write_bytes(workbook_bytes(formula=True))
    (OUTPUT / 'fixtures/aktif.xls').write_bytes(xls_bytes('SQLRESULT', [list(rows), list(rows.values())]))
    print('Admin redesign fixture prepared on separate test port; no private values printed.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('prepare', 'serve', 'finalize'))
    action = p.parse_args().action
    prepare() if action == 'prepare' else getattr(base(), action)()
