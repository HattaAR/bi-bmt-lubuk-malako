"""SQL-only synthetic history fixtures. No source Excel, ETL or production publication."""
from datetime import date,timedelta
from decimal import Decimal
import json
import uuid
from src.etl.historical import classify_dates,VERSION


def records():
    rows=[]
    def add(year,duration,delay,amount=Decimal('10000000')):
        realization=date(year,1,1);maturity=realization+timedelta(days=duration)
        completion=maturity+timedelta(days=delay) if delay is not None else None
        row=classify_dates(realization,maturity,completion)
        row['original_principal']=amount;rows.append(row)
    for duration,count,late in ((90,12,4),(180,9,5),(365,6,4),(366,3,2)):
        for i in range(count):
            add(2020,duration,(1,7,8,30,31,90,91)[i%7] if i<late else 0,
                (Decimal('5000000'),Decimal('10000000'),Decimal('50000000'),Decimal('50000000.01'))[i%4])
    for duration in (90,180,365,366):
        add(2021,duration,0);add(2022,duration,91)
    add(2023,90,None);add(2023,-1,1);add(2023,90,-91)
    add(2020,180,0,None)
    return rows


def publish_fixture(factory,actor,rows=None):
    """Construct one test snapshot directly; refuses a non-test connection."""
    from tests.mysql_support import test_database_name
    from src.database.historical_schema import TABLE_SQL
    rows=records() if rows is None else rows
    with factory() as c:
        with c.cursor() as q:
            q.execute('SELECT DATABASE() AS db');test_database_name(q.fetchone()['db'])
            q.execute("SHOW TABLES LIKE 'fact_pembiayaan_historis'")
            if not q.fetchone():q.execute(TABLE_SQL)
            q.execute("INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,mapping_version,validation_rule_version,status) VALUES('historical',%s,'synthetic','synthetic',%s,'ready')",('Historis sintetis '+uuid.uuid4().hex,VERSION))
            dataset=q.lastrowid
            q.execute('INSERT INTO source_files(original_filename,stored_path,file_sha256,byte_size) VALUES(%s,%s,%s,0)',('synthetic-history.xls','synthetic',uuid.uuid4().hex*2))
            source=q.lastrowid
            for i,row in enumerate(rows):
                q.execute('''INSERT INTO fact_pembiayaan_historis(dataset_version_id,source_file_id,source_sheet,source_row_number,
                    realization_date,original_maturity_date,completion_date,original_principal,contract_duration_days,
                    eligible,target_late,completion_delay_days,date_issues,raw_values)
                    VALUES(%s,%s,'SQLRESULT',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'{}')''',
                    (dataset,source,i+2,*(row[k] for k in ('realization_date','original_maturity_date','completion_date','original_principal',
                        'contract_duration_days','eligible','target_late','completion_delay_days')),json.dumps(row['date_issues'])))
            q.execute("SELECT publication_id FROM current_publications WHERE dataset_kind='historical'");old=q.fetchone()
            q.execute("UPDATE dataset_versions SET status='published' WHERE dataset_version_id=%s",(dataset,))
            q.execute('INSERT INTO dataset_publications(dataset_version_id,published_by,previous_publication_id) VALUES(%s,%s,%s)',(dataset,actor,old['publication_id'] if old else None))
            publication=q.lastrowid
            q.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES('historical',%s) ON DUPLICATE KEY UPDATE publication_id=%s",(publication,publication))
        c.commit()
    return dict(historical_publication=publication,historical_dataset=dataset)
