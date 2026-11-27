"""Run selected remaining checks and retire accounts in DBs created by this run."""
import argparse
import json
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/'docs/screenshots/portfolio-summary'


def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):yield from flatten(item)
        else:yield item


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tests',nargs='+')
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    if not args.label.replace('-','').isalnum():parser.error('Invalid output label')
    from tests.mysql_support import test_database_name,get_test_connection
    test_database_name(os.environ.get('BI_BMT_TEST_DB'))
    os.environ['BI_BMT_MYSQL_TESTS']='1'
    suite=unittest.defaultTestLoader.loadTestsFromNames(args.tests)
    classes={type(item) for item in flatten(suite)}
    existing={cls:getattr(cls,'db_name',None) for cls in classes}
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    cleanup=[]
    for cls in classes:
        db=getattr(cls,'db_name',None)
        if not db or db==existing[cls]:continue
        db=test_database_name(db)
        with get_test_connection(database=db) as connection:
            with connection.cursor() as cursor:
                cursor.execute('UPDATE app_users SET is_active=0,password_hash=NULL')
                cursor.execute('SELECT COUNT(*) AS n FROM app_users WHERE is_active<>0 OR password_hash IS NOT NULL')
                assert cursor.fetchone()['n']==0
            connection.commit()
        cleanup.append(db)
    report=dict(tests=result.testsRun,failures=[dict(test=str(t),trace=trace) for t,trace in result.failures],
        errors=[dict(test=str(t),trace=trace) for t,trace in result.errors],skipped=len(result.skipped),
        own_test_accounts_retired_in=cleanup)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/(args.label+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    raise SystemExit(not result.wasSuccessful())


if __name__=='__main__':main()
