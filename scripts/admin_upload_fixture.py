"""Private synthetic fixture launcher. Always real app.py, never auth bypass."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/admin-upload'
SECRET=ROOT/'tests/.admin-upload-secret.json'


def prepare():
    from tests.mysql_support import create_test_database,get_test_connection
    from tests import test_auth_mysql as auth
    from tests.test_admin_upload import workbook_bytes,reference_bytes
    from types import SimpleNamespace
    from io import BytesIO
    from openpyxl import load_workbook
    if SECRET.exists() or (OUTPUT/'fixture.json').exists():raise SystemExit('Refuse to overwrite fixture/secret')
    db='bi_bmt_test_admin_browser_'+uuid.uuid4().hex[:25]
    create_test_database(db);factory=lambda:get_test_connection(database=db)
    admin,username,password=auth.AuthMySQLTests.user(SimpleNamespace(factory=factory),('admin',))
    executive,exec_name,exec_password=auth.AuthMySQLTests.user(SimpleNamespace(factory=factory),('executive',))
    fixtures=OUTPUT/'fixtures';fixtures.mkdir()
    book=load_workbook(BytesIO(workbook_bytes()));sheet=book.active
    headers=[c.value for c in sheet[1]];original=[c.value for c in sheet[2]]
    for i in range(1,12):
        row=list(original);row[headers.index('no_rekening')]=f'0000{i:05d}'
        row[headers.index('kolektibilitas')]=('L','KL','D','M')[i%4]
        row[headers.index('tgl_jatuh_tempo')]='25-Jun-26';sheet.append(row)
    book.save(fixtures/'Pembiayaan_Aktif_Sintetis.xlsx')
    (fixtures/'kamus_sintetis.xlsx').write_bytes(reference_bytes())
    (OUTPUT/'fixture.json').write_text(json.dumps(dict(database=db,user_id=admin,executive_id=executive,port=8531)))
    SECRET.write_text(json.dumps(dict(username=username,password=password,executive_username=exec_name,executive_password=exec_password)))
    print('New dedicated database and synthetic workbooks prepared. Credentials stored privately.')


def serve():
    from tests.mysql_support import get_test_connection,test_database_name
    cfg=json.loads((OUTPUT/'fixture.json').read_text())
    name=test_database_name(cfg['database'])
    with get_test_connection(database=name):pass
    os.environ['DB_NAME']=name
    os.environ['BI_BMT_REFERENCE_FILE']=str(OUTPUT/'fixtures/kamus_sintetis.xlsx')
    os.environ['BI_BMT_UPLOAD_DIR']=str(OUTPUT/'fixtures/uploads')
    os.chdir(ROOT)
    from streamlit.web.server.server import Server
    from streamlit.runtime.runtime import Runtime
    from streamlit.web import cli
    from scripts.run_dashboard import command_args
    holder={};original=Server.__init__;done=threading.Event()
    def init(self,*a,**k):original(self,*a,**k);holder['server']=self
    Server.__init__=init
    stop=OUTPUT/'server.stop'
    if stop.exists():stop.unlink()
    def monitor():
        while not done.wait(.1):
            if stop.exists() and holder.get('server'):
                Runtime.instance()._get_async_objs().eventloop.call_soon_threadsafe(holder['server'].stop);return
    threading.Thread(target=monitor,daemon=True).start()
    try:
        sys.argv=command_args(port=cfg['port']);cli.main()
    finally:done.set();Server.__init__=original


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','serve'))
    prepare() if parser.parse_args().action=='prepare' else serve()
