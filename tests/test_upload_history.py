from datetime import date
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

from tests.mysql_support import create_test_database,get_test_connection
from tests.upload_history_fixture import populate


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated test database only')
class UploadHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db='bi_bmt_test_upload_hist_'+uuid.uuid4().hex[:24]
        create_test_database(cls.db);cls.factory=staticmethod(lambda:get_test_connection(database=cls.db))
        cls.ids=populate(cls.factory)

    def read(self,**kwargs):
        from src.database.upload_history import get_upload_history
        return get_upload_history(connection_factory=self.factory,**kwargs)

    def detail(self,identifier):
        from src.database.upload_history import get_upload_detail
        return get_upload_detail(identifier,connection_factory=self.factory)

    def test_one_version_per_row_excludes_reference_and_multiple_source_joins(self):
        result=self.read(page_size=50)
        self.assertEqual(result['summary']['total'],self.ids['total'])
        self.assertEqual(len(result['rows']),self.ids['total'])
        self.assertNotIn(self.ids['reference_id'],[r['dataset_version_id'] for r in result['rows']])
        transaction=next(r for r in result['rows'] if r['dataset_version_id']==self.ids['transaction_id'])
        self.assertEqual(transaction['file_count'],2)
        self.assertNotIn('kamus',str(result['rows']).lower())

    def test_ready_past_and_current_publications_are_different(self):
        result=self.read(page_size=50);rows={r['dataset_version_id']:r for r in result['rows']}
        self.assertTrue(rows[self.ids['current_id']]['is_current'])
        self.assertTrue(rows[self.ids['old_id']]['publication_id']);self.assertFalse(rows[self.ids['old_id']]['is_current'])
        self.assertEqual(rows[self.ids['historical_id']]['status'],'ready')
        self.assertIsNone(rows[self.ids['historical_id']]['publication_id'])
        self.assertEqual(result['current']['active']['dataset_version_id'],self.ids['current_id'])
        self.assertIsNone(result['current']['historical'])
        self.assertEqual(self.read(status='current')['summary']['total'],1)
        self.assertEqual(self.read(status='previous')['summary']['total'],1)

    def test_filters_search_literals_summary_and_deterministic_pagination(self):
        result=self.read(search='Kandidat',page_size=5)
        self.assertEqual(result['summary']['total'],7);self.assertEqual(len(result['rows']),5)
        other=self.read(search='Kandidat',page=2,page_size=5)
        self.assertEqual(len(other['rows']),2)
        first={r['dataset_version_id'] for r in result['rows']};second={r['dataset_version_id'] for r in other['rows']}
        self.assertFalse(first&second)
        self.assertEqual(self.read(search='Kandidat',page_size=5)['rows'],result['rows'])
        self.assertEqual(self.read(kind='historical',status='ready')['summary']['total'],1)
        self.assertEqual(self.read(search='transaksi_2.xlsx')['summary']['total'],1)
        self.assertEqual(self.read(search="%' OR 1=1 --")['summary']['total'],0)
        self.assertEqual(self.read(search='kandidat_01')['summary']['total'],1)
        self.assertEqual(self.read(search='%')['summary']['total'],0)
        self.assertEqual(self.read(search='Kandidat',page=999,page_size=5)['page'],2)

    def test_unknown_metadata_is_not_replaced_by_created_or_publish_time(self):
        detail=self.detail(self.ids['current_id'])
        self.assertIsNone(detail['version']['position_date']);self.assertEqual(detail['version']['position_date_status'],'unknown')
        self.assertIsNone(detail['version']['export_date'])
        draft=self.detail(self.ids['draft_id'])
        self.assertIsNone(draft['version']['uploaded_at']);self.assertIsNone(draft['version']['uploaders'])
        self.assertEqual(draft['sources'],[])
        self.assertIsNone(self.detail(self.ids['historical_id'])['version']['uploaders'])

    def test_detail_stored_findings_reconciliation_and_publication_without_excel(self):
        with patch('pathlib.Path.read_bytes',side_effect=AssertionError('Excel/file read forbidden')):
            detail=self.detail(self.ids['current_id'])
        self.assertEqual(detail['finding_counts']['warning'],2)
        self.assertEqual(detail['reconciliation'][0]['summary']['rows'],12)
        self.assertEqual(detail['publication']['previous_publication_id'],self.ids['previous_id'])
        self.assertIn('reference_dictionary',[s['source_role'] for s in detail['sources']])
        self.assertEqual(self.detail(self.ids['invalid_id'])['finding_counts']['blocking'],1)
        self.assertEqual(self.detail(self.ids['historical_id'])['reconciliation'],[])
        self.assertNotIn('stored_path',str(detail))
        self.assertNotIn('000099998888',str(detail))
        with self.assertRaises(ValueError):self.detail(self.ids['reference_id'])

    def test_empty_and_bad_input(self):
        result=self.read(search='does-not-exist')
        self.assertEqual(result['rows'],[]);self.assertEqual(result['summary']['total'],0)
        self.assertEqual(result['page'],1);self.assertEqual(result['pages'],1)
        for arguments in ({'kind':'reference'},{'sort':'DROP TABLE'},{'page_size':1000},{'page':True}):
            with self.subTest(arguments=arguments),self.assertRaises(ValueError):self.read(**arguments)

    def test_read_only_snapshot_and_no_hidden_findings_query(self):
        import pymysql
        from src.database.upload_history import get_upload_history
        connection=self.factory()
        with patch('src.database.upload_history._current') as current:
            def attempt(cursor):cursor.execute('UPDATE dataset_versions SET report_name=report_name')
            current.side_effect=attempt
            with self.assertRaises(pymysql.MySQLError) as caught:get_upload_history(connection_factory=lambda:connection)
            self.assertEqual(caught.exception.args[0],1792)

    def test_admin_actions_deny_executive_and_database_errors_do_not_leak(self):
        from src.auth.admin_actions import read_admin_history,read_admin_history_detail
        from src.auth.service import read_principal
        from src.auth.session import establish_session,AccessDenied
        with patch('src.auth.service.get_connection',self.factory):
            state={};establish_session(state,read_principal(self.ids['executive_id'],connection_factory=self.factory))
            with self.assertRaises(AccessDenied):read_admin_history(state,connection_factory=self.factory)
            with self.assertRaises(AccessDenied):read_admin_history_detail(state,self.ids['current_id'],connection_factory=self.factory)

    def test_pointer_and_rows_use_one_snapshot_during_concurrent_publication_change(self):
        from src.database import upload_history
        original=upload_history._current
        def change_after_pointer(cursor):
            current=original(cursor)
            with self.factory() as other:
                with other.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(self.ids['previous_id'],))
                other.commit()
            return current
        try:
            with patch.object(upload_history,'_current',side_effect=change_after_pointer):
                result=self.read(status='current')
            self.assertEqual(result['current']['active']['dataset_version_id'],self.ids['current_id'])
            self.assertEqual([r['dataset_version_id'] for r in result['rows']],[self.ids['current_id']])
            self.assertEqual(self.read(status='current')['rows'][0]['dataset_version_id'],self.ids['old_id'])
        finally:
            with self.factory() as c:
                with c.cursor() as q:q.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind='active'",(self.ids['publication_id'],))
                c.commit()

    def test_detail_limit_counts_all_and_list_does_not_query_findings(self):
        import pymysql
        original=pymysql.cursors.Cursor.execute
        queries=[]
        def spy(cursor,query,args=None):
            queries.append(query)
            return original(cursor,query,args)
        with patch.object(pymysql.cursors.Cursor,'execute',spy):self.read()
        self.assertFalse(any('validation_findings' in q for q in queries))
        with self.factory() as c:
            with c.cursor() as q:
                q.executemany('INSERT INTO validation_findings(dataset_version_id,rule_code,severity,message) VALUES(%s,%s,%s,%s)',
                    [(self.ids['invalid_id'],'SYNTHETIC_NOTE','warning','Catatan sintetis')]*105)
            c.commit()
        detail=self.detail(self.ids['invalid_id'])
        self.assertEqual(detail['finding_counts']['warning'],105)
        self.assertEqual(len(detail['findings']),100)
        self.assertEqual(detail['findings'][0]['severity'],'blocking')
