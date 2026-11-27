"""Reviewed synthetic ledger only; dates bound to the March 2024 maturity fixture."""
from decimal import Decimal

from tests.mysql_support import test_database_name
from src.database.monitoring import get_monitoring


def install_deposits(holder, snapshot):
    from pymysql import IntegrityError

    common = dict(connection_factory=holder.factory, expected_publication_id=snapshot['publication'])
    upcoming = get_monitoring(scope='all', maturity_group='next30', **common)
    clean = next(row for row in upcoming['rows'] if row['collectibility_code']=='L' and row['overdue_principal']==0)
    code = clean['financing_code']
    assert code not in {r['financing_code'] for r in get_monitoring(scope='review', maturity_group='next30', **common)['rows']}
    with holder.factory() as con, con.cursor() as cur:
        cur.execute('SELECT DATABASE() AS db')
        assert test_database_name(cur.fetchone()['db']) == holder.database
        cur.execute("""CREATE TABLE test_deposit_coverage(publication_id BIGINT,account_id BIGINT,
                    covered_from DATE,covered_through DATE,reviewed BOOLEAN,
                    PRIMARY KEY(publication_id,account_id))""")
        cur.execute("""CREATE TABLE test_deposit_event(publication_id BIGINT,account_id BIGINT,event_id INT,
                    posted_on DATE,internal_code INT,principal DECIMAL(20,2),reversed_on DATE,
                    PRIMARY KEY(publication_id,event_id))""")
        cur.execute("""SELECT active_fact_id,account_id FROM fact_pembiayaan_aktif
                    WHERE dataset_version_id=%s ORDER BY source_row_number""",(snapshot['dataset'],))
        accounts = {row['active_fact_id']:row['account_id'] for row in cur.fetchall()}
        fact_id = int(code.rsplit('-', 1)[1])
        account = accounts[fact_id]
        other, empty = [a for a in accounts.values() if a != account][:2]
        # Bind synthetic export identities as text, including otherwise identical digits.
        for a, number in ((account, '000701'), (other, '701')):
            cur.execute("UPDATE dim_rekening SET account_number=%s WHERE account_id=%s AND source_system_code='TEST'", (number, a))
            cur.execute("SELECT account_id FROM dim_rekening WHERE source_system_code='TEST' AND account_number=%s", (number,))
            assert cur.fetchone()['account_id'] == a
        publication = snapshot['publication']
        for a in (account, other, empty):
            cur.execute("INSERT INTO test_deposit_coverage VALUES (%s,%s,'2020-01-01','2024-03-01',1)", (publication,a))
        insert = "INSERT INTO test_deposit_event VALUES (%s,%s,%s,%s,%s,%s,%s)"
        for event_id, day, kind, amount, reversed_on in (
            (1,'2019-12-31',300,801,None), (2,'2020-01-01',300,5,None),
            (3,'2024-02-28',300,41,None), (4,'2024-02-29',300,42,None),
            (5,'2024-02-29',300,42,None), (6,'2024-03-01',300,43,'2024-03-02'),
            (7,'2024-03-01',300,901,'2024-03-01'), (8,'2024-03-02',300,902,None),
            (9,'2024-03-01',100,903,None), (10,'2024-03-01',300,0,None)):
            cur.execute(insert, (publication,account,event_id,day,kind,amount,reversed_on))
        cur.execute(insert, (publication,other,11,'2020-01-01',300,904,None))
        cur.execute(insert, (publication,other,12,'2019-12-31',300,905,None))
        try:
            cur.execute(insert, (publication,account,5,'2024-02-29',300,42,None))
        except IntegrityError as error:
            assert error.args[0]==1062
        else:
            raise AssertionError('Impor ulang event yang sama diterima.')
        con.commit()
    def read(fact):
        from src.database.active_review import financing_code
        return get_monitoring(scope='all', detail_code=financing_code(snapshot['dataset'],fact),
                              **common)['detail']['recent_deposits']
    received = read(fact_id)
    assert [(str(r['posted_on']), r['principal']) for r in received] == [
        ('2024-03-01', Decimal(43)), ('2024-02-29', Decimal(42)), ('2024-02-29', Decimal(42))]
    assert [r['principal'] for r in read(next(f for f,a in accounts.items() if a==other))] == [Decimal(904)]
    assert read(next(f for f,a in accounts.items() if a==empty)) == []
    assert read(next(f for f,a in accounts.items() if a not in (other,empty,account))) is None
    return code
