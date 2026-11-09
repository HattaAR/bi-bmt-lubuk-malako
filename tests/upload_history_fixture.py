"""Metadata-only synthetic inventory; no real Excel, ETL, or portfolio records."""
from datetime import datetime,date
import hashlib
import json
from types import SimpleNamespace
import uuid
from tests import test_auth_mysql as auth


def populate(factory):
    admin,username,password=auth.AuthMySQLTests.user(SimpleNamespace(factory=factory),('admin',))
    executive,exec_user,exec_password=auth.AuthMySQLTests.user(SimpleNamespace(factory=factory),('executive',))
    with factory() as c:
        with c.cursor() as q:
            def version(kind,name,status,position=None):
                q.execute('''INSERT INTO dataset_versions(dataset_kind,report_name,status,position_date,
                    position_date_status,schema_version,mapping_version,validation_rule_version,created_at)
                    VALUES(%s,%s,%s,%s,%s,'synthetic-v1','synthetic-v1','synthetic-v1','2026-10-20 07:00:00')''',
                    (kind,name,status,position,'confirmed' if position else 'unknown'))
                return q.lastrowid
            def source(dataset,name,role,*,known=True,uploaded='2026-10-20 06:45:00',sheet='SQLRESULT'):
                q.execute('''INSERT INTO source_files(original_filename,stored_path,file_sha256,byte_size,uploaded_by,uploaded_at)
                    VALUES(%s,'not-a-readable-file',%s,128,%s,%s)''',
                    (name,hashlib.sha256(uuid.uuid4().bytes).hexdigest(),admin if known else None,uploaded))
                identifier=q.lastrowid
                q.execute('INSERT INTO dataset_sources VALUES(%s,%s,%s,%s)',(dataset,identifier,role,sheet))
                return identifier
            def finding(dataset,rule,severity,message,row=None):
                q.execute('''INSERT INTO validation_findings(dataset_version_id,rule_code,severity,message,source_row_number,affected_function)
                    VALUES(%s,%s,%s,%s,%s,'synthetic_history')''',(dataset,rule,severity,message,row))
            ref=version('reference','Kamus bukan unggahan pembiayaan','ready')
            ref_file=source(ref,'kamus-jangan-dihitung.xlsx','reference_dictionary',sheet='SQLRESULT1')
            old=version('active','Pembiayaan Aktif — Sebelumnya','published',date(2026,6,30))
            source(old,'aktif_lama.xlsx','active_primary',uploaded='2026-10-19 07:00:00')
            current=version('active','Pembiayaan Aktif — Posisi Belum Dikonfirmasi','published')
            main=source(current,'aktif_kini.xlsx','active_primary',uploaded='2026-10-20 07:00:00')
            # Reference link must not multiply financing rows/counts/upload dates.
            for identifier in (old,current):q.execute('INSERT INTO dataset_sources VALUES(%s,%s,%s,%s)',(identifier,ref_file,'reference_dictionary','SQLRESULT1'))
            q.execute('INSERT INTO dataset_publications(dataset_version_id,reference_dataset_version_id,published_by) VALUES(%s,%s,%s)',(old,ref,admin));prior=q.lastrowid
            q.execute('''INSERT INTO dataset_publications(dataset_version_id,reference_dataset_version_id,published_by,previous_publication_id)
                VALUES(%s,%s,%s,%s)''',(current,ref,admin,prior));publication=q.lastrowid
            q.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES('active',%s)",(publication,))
            finding(current,'POSITION_DATE_UNKNOWN','warning','Tanggal posisi belum dikonfirmasi.')
            finding(current,'MATURITY_BEFORE_REALIZATION','warning','{"reason":"Tanggal analitik NULL","raw":"000099998888"}',2)
            control=dict(rows=12,unique_accounts=12,totals=dict(jml_pinjaman='1200.00',saldo_nominatif='960.00',tunggakan_pokok='120.00'),collectibility=dict(L=9,KL=1,D=1,M=1))
            finding(current,'RECONCILIATION_PASSED','information',json.dumps(control))
            historical=version('historical','Pembiayaan Historis','ready');source(historical,'historis.xlsx','historical_main',known=False)
            invalid=version('active','Laporan Perlu Perbaikan','invalid');source(invalid,'kolom_kurang.xlsx','active_primary',uploaded='2026-10-20 06:30:00')
            finding(invalid,'MISSING_REQUIRED_COLUMN','blocking','Kolom saldo_nominatif tidak ditemukan.')
            draft=version('active','Draft tanpa berkas','draft')
            transaction=version('transactions','Transaksi tersimpan','ready')
            a=source(transaction,'transaksi_1.xlsx','transactions_main');source(transaction,'transaksi_2.xlsx','transactions_main')
            q.execute('INSERT INTO dataset_sources VALUES(%s,%s,%s,%s)',(transaction,a,'transactions_main','Sheet kedua'))
            fillers=[]
            for i in range(7):
                identifier=version('active',f'Kandidat {i+1:02d}','validating' if i==0 else 'ready')
                source(identifier,f'kandidat_{i+1:02d}.xlsx','active_primary',known=i!=1,uploaded='2026-10-18 07:00:00');fillers.append(identifier)
        c.commit()
    return dict(admin_id=admin,executive_id=executive,reference_id=ref,current_id=current,old_id=old,historical_id=historical,
        invalid_id=invalid,draft_id=draft,transaction_id=transaction,fillers=fillers,publication_id=publication,previous_id=prior,
        total=13,username=username,password=password,executive_username=exec_user,executive_password=exec_password)
