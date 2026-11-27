"""Isolated, fictional Admin presentation kit; never loads production records.

Setup reads only production DDL and an integrity digest. New schema/data/users
are written only to a newly named demo DB. Reset creates another fresh DB;
it never drops or empties an existing database.
"""
import argparse
from contextlib import contextmanager
from datetime import date,datetime
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
HOME=ROOT/'data/demo/admin'
PRIVATE=HOME/'private'
CONFIG=PRIVATE/'config.json'
SCOPE='DEMO SINTETIS — seluruh pembiayaan cabang fiktif; bukan data BMT.'
PROTECTED=['.env','dev.cmd','scripts/run_dashboard.py','requirements.txt',
           *[p.relative_to(ROOT).as_posix() for folder in ('data/raw','models/lightgbm_6fitur')
             for p in (ROOT/folder).rglob('*') if p.is_file()]]


def checked_database(name):
    if not re.fullmatch(r'bi_bmt_demo_admin_[a-f0-9]{12}',name or ''):
        raise ValueError('Database demo tidak sesuai penanda; operasi ditolak.')
    return name


def active_rows(update=False):
    # All identifiers, names, amounts and dates below are invented for this demo.
    specs=[('L',20,18,0,'DM01','DS01'),('L',15,12,0,'DM01','DS02'),
        ('L',12,10,Decimal('.5'),'DM02','DS01'),('L',10,8,0,'DM02','DS03'),
        ('KL',10,6,1,'DM01','DS01'),('KL',8,4,Decimal('.5'),'DM02','DS02'),
        ('D',8,3,Decimal('1.5'),'DM03','DS03'),('M',6,2,1,'DM03','DS01')]
    if update:
        specs=[(c,p,o,a,m,s) for (c,p,_,_,m,s),o,a in zip(specs,
            (17,11,9,7,5,3,2,1),(0,0,0,0,0,Decimal('.25'),Decimal('.75'),Decimal('.5')))]
        specs[4]=('L',*specs[4][1:])
        specs.extend([('L',18,16,0,'DM01','DS03'),('L',12,10,0,'DM03','DS02')])
    result=[]
    for i,(c,p,o,a,m,s) in enumerate(specs,1):
        result.append(dict(no_rekening=f'000DEMO{i:04d}',kode_group1=m,kode_group2=s,
            tgl_realisasi=datetime(2026,1,31),tgl_jatuh_tempo=datetime(2027,1,31),
            jml_pinjaman=int(Decimal(p)*1000000),saldo_nominatif=int(Decimal(o)*1000000),
            tunggakan_pokok=int(Decimal(a)*1000000),kolektibilitas=c,
            bi_jangka_waktu=12,bi_margin=1.25,sisa_margin=0,satuan_waktu_angsuran='01',
            akad=1,jenis_pinjaman='01',type_pinjaman='02',angsuranke=1,tunggakan_basil=0))
    return result


def workbook(path,sheet,rows):
    from openpyxl import Workbook,load_workbook
    if path.exists():
        saved=load_workbook(path,read_only=True,data_only=False)
        try:
            wanted=[tuple(rows[0]),*[tuple(r[k] for k in rows[0]) for r in rows]]
            if saved.sheetnames!=[sheet] or list(saved[sheet].values)!=wanted:
                raise ValueError('Berkas demo sudah ada dengan isi berbeda; tidak ditimpa')
        finally:saved.close()
        return
    book=Workbook();page=book.active;page.title=sheet
    columns=list(rows[0]);page.append(columns)
    for row in rows:page.append([row[k] for k in columns])
    page.freeze_panes='A2';page.auto_filter.ref=page.dimensions
    for column in page.columns:page.column_dimensions[column[0].column_letter].width=24
    for row in page.iter_rows(min_row=2):
        for col,cell in zip(columns,row):
            if col in ('no_rekening','kode_group1','kode_group2'):cell.number_format='@'
            elif col.startswith('tgl_'):cell.number_format='yyyy-mm-dd'
    path.parent.mkdir(parents=True,exist_ok=True);book.save(path)


def expected(rows):
    count=len(rows);out=sum(Decimal(r['saldo_nominatif']) for r in rows)
    npf=sum(Decimal(r['saldo_nominatif']) for r in rows if r['kolektibilitas'] in ('KL','D','M'))
    return dict(contracts=count,original_principal=str(sum(Decimal(r['jml_pinjaman']) for r in rows)),
        outstanding_principal=str(out),overdue_principal=str(sum(Decimal(r['tunggakan_pokok']) for r in rows)),
        contracts_with_arrears=sum(r['tunggakan_pokok']>0 for r in rows),
        npf_contracts=sum(r['kolektibilitas'] in ('KL','D','M') for r in rows),npf_outstanding=str(npf),
        npf_percent=str(npf/out*100),collectibility={c:sum(r['kolektibilitas']==c for r in rows) for c in ('L','KL','D','M')})


def make_files():
    rows=active_rows();updated=active_rows(True)
    workbook(HOME/'files/demo_01_valid.xlsx','SQLRESULT',rows)
    workbook(HOME/'files/demo_02_pembaruan.xlsx','SQLRESULT',updated)
    bad=[dict(r) for r in rows];bad[1]['saldo_nominatif']=-100;bad[-1]['no_rekening']=bad[0]['no_rekening']
    workbook(HOME/'files/demo_03_validasi_gagal.xlsx','SQLRESULT',bad)
    workbook(HOME/'referensi/kamus_demo.xlsx','SQLRESULT1',[
        dict(kode_group1=f'DM{i:02d}',deskripsi_group1=f'Petugas Demo {c}',
             kode_group2=f'DS{i:02d}',deskripsi_group2=s)
        for i,c,s in ((1,'A','Sektor Demo Dagang'),(2,'B','Sektor Demo Produksi'),(3,'C','Sektor Demo Jasa'))])
    target={'demo_01_valid.xlsx':expected(rows),'demo_02_pembaruan.xlsx':expected(updated)}
    path=HOME/'expected-kpi.json'
    if path.exists() and json.loads(path.read_text())!=target:raise ValueError('Nilai harapan demo berbeda; tidak ditimpa')
    if not path.exists():path.write_text(json.dumps(target,indent=2))


def metadata(index):
    return dict(report_name=f'Demo Fiktif — Posisi {"Juli" if index==1 else "Agustus"} 2026',
        scope_description=SCOPE,position_unknown=False,position_date=date(2026,7 if index==1 else 8,31),
        export_unknown=False,export_date=date(2026,8 if index==1 else 9,1),
        export_month=8 if index==1 else 9,export_year=2026)


def validate_files():
    from src.services.admin_upload import normalize_metadata,prepare_upload
    from src.etl.active_candidate import CandidateValidationError
    results={}
    for index,name in enumerate(('demo_01_valid.xlsx','demo_02_pembaruan.xlsx','demo_03_validasi_gagal.xlsx'),1):
        try:
            candidate=prepare_upload(name,(HOME/'files'/name).read_bytes(),normalize_metadata(metadata(min(index,2))),
                reference_path=HOME/'referensi/kamus_demo.xlsx',storage_root=HOME/'validation-cache')
            if index==3:raise AssertionError('File gagal harus ditolak validator asli')
            target=json.loads((HOME/'expected-kpi.json').read_text())[name]
            assert candidate.summary['rows']==target['contracts']
            assert candidate.summary['unique_accounts']==target['contracts']
            assert candidate.summary['unmapped_marketing']==candidate.summary['unmapped_sector']==0
            for source,key in (('jml_pinjaman','original_principal'),('saldo_nominatif','outstanding_principal'),('tunggakan_pokok','overdue_principal')):
                assert candidate.summary['totals'][source]==Decimal(target[key])
            results[name]=dict(valid=True,rows=candidate.summary['rows'],warnings=[f.rule_code for f in candidate.findings if f.severity=='warning'])
        except CandidateValidationError as error:
            if index!=3:raise
            rules=sorted({f.rule_code for f in error.findings if f.severity=='blocking'})
            assert {'ACCOUNT_DUPLICATE','CORE_MONEY_INVALID'}<=set(rules)
            results[name]=dict(valid=False,blocking_rules=rules)
    (HOME/'validation.json').write_text(json.dumps(results,indent=2));return results


def port_free(port):
    with socket.socket() as probe:
        probe.settimeout(1)
        return probe.connect_ex(('127.0.0.1',port))!=0


def choose_port():
    for port in range(8581,8596):
        if port_free(port):return port
    raise ValueError('Tidak ada port demo kosong pada rentang yang disediakan.')


def demo_connection(database):
    from src.database.connection import get_connection
    checked_database(database)
    connection=get_connection(database=database)
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT DATABASE() AS name')
            if cursor.fetchone()['name']!=database:raise ValueError('Koneksi bukan database demo')
        return connection
    except Exception:
        connection.close();raise


@contextmanager
def scoped_connection(database):
    connection=demo_connection(database)
    try:yield connection
    finally:connection.close()


def load_demo():
    from dotenv import load_dotenv
    cfg=json.loads(CONFIG.read_text());checked_database(cfg['database'])
    folder=PRIVATE/cfg['generation']
    if not re.fullmatch(r'generation_[a-f0-9]{12}',cfg['generation']):raise ValueError('Generasi demo tidak sah')
    marker=json.loads((folder/'owner.json').read_text())
    if marker['database']!=cfg['database'] or marker['token']!=cfg['token']:raise ValueError('Penanda kepemilikan demo tidak cocok')
    load_dotenv(folder/'demo.env',override=True)
    if (os.getenv('DB_NAME')!=cfg['database'] or os.getenv('BI_BMT_DEMO_MODE')!='1'
            or os.getenv('DB_USER')!='bmt_demo_'+cfg['generation'].removeprefix('generation_')):
        raise ValueError('Konfigurasi target demo tidak cocok')
    return cfg


def provision(*,reset=False):
    from dotenv import load_dotenv,dotenv_values
    from src.database.connection import get_connection
    from scripts.model_ui_fixture import production_fingerprint
    if CONFIG.exists():
        if not reset:raise ValueError('Demo sudah tersedia; setup tidak menimpa konfigurasi')
        previous=json.loads(CONFIG.read_text());checked_database(previous['database'])
        if not port_free(previous['port']):raise ValueError('Tutup server demo sendiri dengan Ctrl+C sebelum reset')
    elif reset:raise ValueError('Belum ada demo yang dapat direset')
    PRIVATE.mkdir(parents=True,exist_ok=True)
    load_dotenv(ROOT/'.env',override=True)
    baseline=dict(production=production_fingerprint(),files={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in PROTECTED})
    # Schema metadata only: no SELECT of production records/users/lookup rows.
    with get_connection() as source:
        with source.cursor() as cursor:
            cursor.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
            names=sorted(next(iter(row.values())) for row in cursor.fetchall())
            if any(not re.fullmatch('[A-Za-z0-9_]+',n) for n in names):raise ValueError('Unexpected schema name')
            cursor.execute('SELECT TABLE_NAME AS child, REFERENCED_TABLE_NAME AS parent FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL')
            dependencies={name:set() for name in names}
            for row in cursor.fetchall():
                if row['child']!=row['parent']:dependencies[row['child']].add(row['parent'])
            definitions={}
            for name in names:
                cursor.execute('SHOW CREATE TABLE '+name)
                definitions[name]=re.sub(r' AUTO_INCREMENT=\d+','',cursor.fetchone()['Create Table'])
    identity=uuid.uuid4().hex[:12];database=checked_database('bi_bmt_demo_admin_'+identity)
    db_user='bmt_demo_'+identity;db_password=secrets.token_urlsafe(30)
    with get_connection(database='information_schema') as provisioner:
        with provisioner.cursor() as cursor:
            cursor.execute('CREATE DATABASE '+database+' CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    with scoped_connection(database) as connection:
        with connection.cursor() as cursor:
            remaining=dict(dependencies)
            while remaining:
                ready=sorted(n for n,parents in remaining.items() if not parents.intersection(remaining))
                if not ready:raise ValueError('Dependensi skema tidak dapat diurutkan')
                for name in ready:cursor.execute(definitions[name]);del remaining[name]
            cursor.executemany('INSERT INTO dim_kolektibilitas(collectibility_code,collectibility_name,display_order,is_npf_category) VALUES(%s,%s,%s,%s)',
                [('L','Lancar',1,False),('KL','Kurang Lancar',2,True),('D','Diragukan',3,True),('M','Macet',4,True),('UNKNOWN','Tidak dikenali',99,False)])
        connection.commit()
    # Separate least-privilege database login: no grant on bi_bmt or global data.
    with get_connection(database='information_schema') as provisioner:
        with provisioner.cursor() as cursor:
            cursor.execute('CREATE USER %s@%s IDENTIFIED BY %s',(db_user,'localhost',db_password))
            cursor.execute('GRANT SELECT, INSERT, UPDATE, DELETE ON '+database+'.* TO %s@%s',(db_user,'localhost'))
    from src.database.bootstrap_admin import bootstrap_first_admin
    from src.database.executive_accounts import create_executive
    factory=lambda:demo_connection(database)
    admin_name='demo_admin';exec_name='demo_pimpinan'
    admin_pass=secrets.token_urlsafe(18);exec_pass=secrets.token_urlsafe(18)
    admin_id=bootstrap_first_admin(admin_name,'Administrator Demo',admin_pass,connection_factory=factory)
    exec_id=create_executive(admin_name,admin_pass,exec_name,'Pimpinan Demo',exec_pass,connection_factory=factory)
    generation='generation_'+identity;folder=PRIVATE/generation;folder.mkdir()
    cfg=dict(database=database,generation=generation,port=choose_port(),token=secrets.token_hex(24),
        admin_id=admin_id,executive_id=exec_id)
    values={k:v for k,v in dotenv_values(ROOT/'.env').items() if k.startswith('DB_') and v is not None}
    values.update(DB_NAME=database,DB_USER=db_user,DB_PASSWORD=db_password,
        BI_BMT_MODEL_UI_ENABLED='0',BI_BMT_MODEL_UI_DATABASE=database,BI_BMT_DEMO_MODE='1',
        BI_BMT_REFERENCE_FILE=str(HOME/'referensi/kamus_demo.xlsx'),BI_BMT_UPLOAD_DIR=str(folder/'uploads'))
    # JSON quoting is accepted by python-dotenv; no shell interpolation involved.
    (folder/'demo.env').write_text('\n'.join(k+'='+json.dumps(v,ensure_ascii=False) for k,v in values.items())+'\n')
    (folder/'owner.json').write_text(json.dumps(dict(database=database,token=cfg['token'])))
    (folder/'baseline.json').write_text(json.dumps(baseline,indent=2))
    private=dict(username=admin_name,password=admin_pass,executive_username=exec_name,executive_password=exec_pass)
    (folder/'browser-accounts.json').write_text(json.dumps(private))
    (PRIVATE/'AKUN_DEMO.txt').write_text('AKUN SINTETIS — HANYA DATABASE DEMO\n\nAdmin\nUsername: '+admin_name+'\nPassword: '+admin_pass+'\n\nPimpinan\nUsername: '+exec_name+'\nPassword: '+exec_pass+'\n',encoding='utf-8')
    CONFIG.write_text(json.dumps(cfg,indent=2))
    make_files();validation=validate_files()
    with scoped_connection(database) as c:
        with c.cursor() as q:
            q.execute('SELECT COUNT(*) AS n FROM current_publications');assert q.fetchone()['n']==0
            q.execute('SELECT COUNT(*) AS n FROM fact_pembiayaan_aktif');assert q.fetchone()['n']==0
    assert production_fingerprint()==baseline['production']
    assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in baseline['files'].items())
    launcher=HOME/'JALANKAN_DEMO.cmd'
    launcher_text='@echo off\ncd /d "%~dp0..\\..\\.."\n".venv\\Scripts\\python.exe" scripts/demo_admin.py serve\n'
    if launcher.exists() and launcher.read_text()!=launcher_text:raise ValueError('Launcher demo sudah berbeda; tidak ditimpa')
    if not launcher.exists():launcher.write_text(launcher_text)
    print(json.dumps(dict(demo_ready=True,port=cfg['port'],files=list(validation),initial_publications=0,production_unchanged=True)))


def serve():
    cfg=load_demo()
    if not port_free(cfg['port']):raise ValueError('Port demo sedang digunakan; tidak menghentikan proses lain')
    with scoped_connection(cfg['database']) as c:
        with c.cursor() as q:
            q.execute('SHOW GRANTS FOR CURRENT_USER');grants=[next(iter(r.values())) for r in q.fetchall()]
            assert not any('ALL PRIVILEGES ON *.*' in g or 'ON `bi_bmt`.' in g for g in grants)
    # Process-local connection restriction, including services that captured the
    # public get_connection function as a default. Does not patch auth or SQL.
    from src.database import connection as connections
    original=connections._new_connection
    def demo_only(*,database=None):
        if os.getenv('DB_NAME')!=cfg['database'] or database not in (None,cfg['database']):
            raise ValueError('Koneksi di luar target demo ditolak')
        result=original(database=cfg['database'])
        try:
            with result.cursor() as q:
                q.execute('SELECT DATABASE() AS name')
                if q.fetchone()['name']!=cfg['database']:raise ValueError('Target koneksi demo berubah')
            return result
        except BaseException:result.close();raise
    connections._new_connection=demo_only
    from scripts.run_dashboard import create_app,launch_options
    app=create_app(port=cfg['port'],development=False)
    try:app.run(config=launch_options(port=cfg['port'],development=False))
    finally:connections._new_connection=original


def inspect():
    cfg=load_demo()
    from src.database.active_kpis import get_active_kpis
    with scoped_connection(cfg['database']) as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT * FROM current_publications')
            pointers=cursor.fetchall()
    snapshot=get_active_kpis(connection_factory=lambda:demo_connection(cfg['database']))
    print(json.dumps(dict(database=cfg['database'],port=cfg['port'],pointers=pointers,kpis=snapshot),default=str))


def audit():
    """Integrity/least-privilege verification only; no scoring or data writes."""
    from dotenv import load_dotenv
    from src.database.connection import get_connection
    from scripts.model_ui_fixture import production_fingerprint
    cfg=json.loads(CONFIG.read_text());checked_database(cfg['database'])
    baseline=json.loads((PRIVATE/cfg['generation']/'baseline.json').read_text())
    checks=dict(protected_unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
        for n,h in baseline['files'].items()))
    load_dotenv(ROOT/'.env',override=True)
    if os.getenv('DB_NAME')!='bi_bmt':raise ValueError('Sumber fingerprint bukan bi_bmt')
    checks['production_unchanged']=production_fingerprint()==baseline['production']
    report_path=HOME/'bukti/browser.json'
    if report_path.exists():
        browser=json.loads(report_path.read_text());old=checked_database(browser['source_database'])
        with scoped_connection(old) as c:
            with c.cursor() as q:
                q.execute('START TRANSACTION READ ONLY')
                q.execute('SELECT COUNT(*) AS n FROM dataset_publications');publications=q.fetchone()['n']
                q.execute('SELECT COUNT(*) AS n FROM fact_pembiayaan_aktif');facts=q.fetchone()['n']
            c.rollback()
        checks['tested_history_retained']=publications==2 and facts==18
        copies=[]
        for path in PRIVATE.glob('generation_*/owner.json'):
            if json.loads(path.read_text())['database']==old:copies=list((path.parent/'uploads').glob('*/*.xlsx'))
        checks['demo_excel_unchanged_since_browser']=all(
            any(p.name==name and hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((HOME/'files'/name).read_bytes()).digest() for p in copies)
            for name in ('demo_01_valid.xlsx','demo_02_pembaruan.xlsx','demo_03_validasi_gagal.xlsx'))
    generations=[]
    for owner in PRIVATE.glob('generation_*/owner.json'):
        name=checked_database(json.loads(owner.read_text())['database'])
        with scoped_connection(name) as c:
            with c.cursor() as q:
                q.execute('START TRANSACTION READ ONLY')
                counts={}
                for table in ('fact_pembiayaan_aktif','dataset_publications','current_publications'):
                    q.execute('SELECT COUNT(*) AS n FROM '+table);counts[table]=q.fetchone()['n']
            c.rollback()
        generations.append(dict(database=name,is_current_configuration=name==cfg['database'],counts=counts))
    (HOME/'bukti/demo-generations.json').write_text(json.dumps(generations,indent=2))
    load_demo()
    import pymysql
    denied=False
    with scoped_connection(cfg['database']) as c:
        with c.cursor() as q:
            try:q.execute('SELECT 1 FROM bi_bmt.fact_pembiayaan_aktif LIMIT 0')
            except pymysql.MySQLError as error:
                denied=bool(error.args and error.args[0] in (1044,1142))
        c.rollback()
    checks['demo_login_cannot_select_production']=denied
    checks['private_config_ignored']=os.system('git check-ignore --quiet data/demo/admin/private/config.json')==0
    output=HOME/'bukti';output.mkdir(exist_ok=True)
    (output/'integrity-after.json').write_text(json.dumps(checks,indent=2))
    print(json.dumps(checks))
    if not all(checks.values()):raise ValueError('Pemeriksaan integritas demo belum lulus')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('setup','serve','reset','validate','inspect','audit'))
    parser.add_argument('--confirm-new-demo',action='store_true')
    args=parser.parse_args()
    try:
        if args.action=='setup':provision()
        elif args.action=='reset':
            if not args.confirm_new_demo:raise ValueError('Reset memerlukan --confirm-new-demo; database lama tetap dipertahankan')
            provision(reset=True)
        elif args.action=='serve':serve()
        elif args.action=='inspect':inspect()
        elif args.action=='audit':audit()
        else:print(json.dumps(validate_files()))
    except Exception as error:
        # Driver/SQL exception messages may contain login names; do not print them.
        print('Demo belum dapat disiapkan/dijalankan. Jenis masalah: '+type(error).__name__+'. Tidak ada pesan driver/kredensial yang dicetak.',file=sys.stderr)
        raise SystemExit(1)
