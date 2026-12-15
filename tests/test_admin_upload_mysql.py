"""Full real Excel -> existing ETL -> preview/publish, isolated MySQL only."""
from datetime import date
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

from tests.mysql_support import create_test_database,get_test_connection
from tests import test_auth_mysql as authfixtures
from tests.test_admin_upload import workbook_bytes,reference_bytes,metadata
from tests.test_active_candidate import active_row
from openpyxl import Workbook
from io import BytesIO
from src.auth.session import establish_session,AccessDenied,AuthenticationRequired
from src.auth.service import read_principal


@unittest.skipUnless(os.getenv('BI_BMT_MYSQL_TESTS')=='1','Dedicated MySQL database required')
class AdminUploadMySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db='bi_bmt_test_admin_'+uuid.uuid4().hex
        create_test_database(cls.db)
        cls.factory=staticmethod(lambda:get_test_connection(database=cls.db))
        cls.files=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.files.cleanup)

    def setUp(self):
        # Content hashes reuse their first stored path; keep sources throughout
        # the class, as production's immutable upload storage does.
        self.root=Path(self.files.name)/uuid.uuid4().hex;self.root.mkdir()
        self.ref=self.root/'dictionary.xlsx';self.ref.write_bytes(reference_bytes())
        self.actor,self.username,self.password=authfixtures.AuthMySQLTests.user(SimpleNamespace(factory=self.factory),('admin',))
        self.state={};principal=read_principal(self.actor,connection_factory=self.factory);establish_session(self.state,principal)
        self.guard=patch('src.auth.session.read_principal')
        # Default-bound loader is patched at the authentication query boundary.
        for target in ('src.auth.service.get_connection','src.auth.admin_actions.get_connection'):
            mock=patch(target,self.factory);mock.start();self.addCleanup(mock.stop)

    def validate(self,body=None,**changes):
        from src.auth.admin_actions import validate_upload
        values=metadata();values.update(changes)
        values['report_name']+=' '+uuid.uuid4().hex[:8]
        return validate_upload(self.state,'synthetic.xlsx',body or workbook_bytes(),values,reference_path=self.ref,storage_root=self.root/'uploads')

    def current(self):
        with self.factory() as c:
            with c.cursor() as q:
                q.execute("SELECT publication_id FROM current_publications WHERE dataset_kind='active'")
                row=q.fetchone();return row['publication_id'] if row else None

    def test_real_file_metadata_idempotent_explicit_load_preview_publish(self):
        from src.auth.admin_actions import load_upload,preview_upload,publish_upload
        result=self.validate();self.assertTrue(result['valid']);self.assertGreater(len(result['findings']),0)
        flow=self.state['admin_workflow'];self.assertNotIn('loaded',flow)
        stored=load_upload(self.state,warnings_acknowledged=True)
        self.assertEqual(stored.dataset_version_id,load_upload(self.state,warnings_acknowledged=True).dataset_version_id)
        preview=preview_upload(self.state);self.assertTrue(preview['can_publish'])
        self.assertIsNone(preview['candidate']['position_date']);self.assertEqual(preview['reconciliation']['rows'],1)
        publication=publish_upload(self.state,confirmed=True)
        repeated=publish_upload(self.state,confirmed=True)
        self.assertEqual(publication['publication_id'],repeated['publication_id'])
        with self.factory() as c:
            with c.cursor() as q:
                q.execute('SELECT report_name,scope_description FROM dataset_versions WHERE dataset_version_id=%s',(stored.dataset_version_id,))
                row=q.fetchone();self.assertEqual(row['report_name'],flow['candidate'].report_metadata['report_name'])
                self.assertEqual(json.loads(row['scope_description'])['report_metadata']['scope_description'],'Cakupan sintetis')

    def test_blocking_input_and_missing_confirmation_cannot_load_or_publish(self):
        from src.auth.admin_actions import load_upload,publish_upload
        result=self.validate(workbook_bytes(duplicate=True));self.assertFalse(result['valid'])
        self.assertTrue(any(f.severity=='blocking' for f in result['findings']))
        with self.assertRaises(ValueError):load_upload(self.state,warnings_acknowledged=True)
        with self.assertRaises(ValueError):publish_upload(self.state,confirmed=False)
        self.validate()
        with self.assertRaises(ValueError):load_upload(self.state,warnings_acknowledged=False)

    def test_confirmed_position_and_metadata_change_create_new_identity(self):
        from src.auth.admin_actions import load_upload,preview_upload
        self.validate(position_unknown=False,position_date=date(2026,7,31),export_unknown=False,export_month=7,export_year=2026)
        first=load_upload(self.state,warnings_acknowledged=True)
        preview=preview_upload(self.state)
        self.assertEqual(preview['candidate']['position_date'],date(2026,7,31))
        self.assertNotIn('POSITION_DATE_UNKNOWN',[r['rule_code'] for r in preview['warnings']])
        self.validate();second=load_upload(self.state,warnings_acknowledged=True)
        self.assertNotEqual(first.dataset_version_id,second.dataset_version_id)

    def test_executive_and_revoked_admin_denied_before_writes(self):
        from src.auth.admin_actions import validate_upload,load_upload
        actor,_,_=authfixtures.AuthMySQLTests.user(SimpleNamespace(factory=self.factory),('executive',))
        other={};establish_session(other,read_principal(actor,connection_factory=self.factory))
        with self.assertRaises(AccessDenied):validate_upload(other,'x.xlsx',workbook_bytes(),metadata(),reference_path=self.ref)
        self.validate()
        with self.factory() as c:
            with c.cursor() as q:q.execute("DELETE FROM app_user_roles WHERE user_id=%s AND role_code='admin'",(self.actor,))
            c.commit()
        with self.assertRaises(AuthenticationRequired):load_upload(self.state,warnings_acknowledged=True)

    def test_load_and_publish_failures_roll_back_preserving_previous_pointer(self):
        from src.auth.admin_actions import load_upload,preview_upload,publish_upload
        self.validate();old=self.current()
        with patch('src.database.active_candidates.reconcile_candidate',side_effect=ValueError('synthetic rollback')):
            with self.assertRaises(ValueError):load_upload(self.state,warnings_acknowledged=True)
        self.assertNotIn('loaded',self.state['admin_workflow']);self.assertEqual(self.current(),old)
        load_upload(self.state,warnings_acknowledged=True);preview_upload(self.state)
        from src.database.publications import _set_current
        def fail_after_pointer(*a,**k):_set_current(*a,**k);raise ValueError('synthetic rollback')
        with patch('src.database.publications._set_current',side_effect=fail_after_pointer):
            with self.assertRaises(ValueError):publish_upload(self.state,confirmed=True)
        self.assertEqual(self.current(),old)

    def _distinct_workbook(self, outstanding):
        row={k:v.value for k,v in active_row(saldo_nominatif=outstanding,tgl_jatuh_tempo='25-Jun-85').items()}
        book=Workbook();sheet=book.active;sheet.title='SQLRESULT'
        sheet.append(list(row));sheet.append(list(row.values()))
        buf=BytesIO();book.save(buf);return buf.getvalue()

    def test_stale_preview_and_changed_source_are_rejected(self):
        from src.auth.admin_actions import load_upload,preview_upload,publish_upload
        self.validate(self._distinct_workbook('81.05'));load_upload(self.state,warnings_acknowledged=True);preview_upload(self.state)
        original=self.state['admin_workflow'].copy()
        self.validate(self._distinct_workbook('82.05'));load_upload(self.state,warnings_acknowledged=True);preview_upload(self.state);latest=publish_upload(self.state,confirmed=True)
        self.state['admin_workflow']=original
        with self.assertRaises(ValueError):publish_upload(self.state,confirmed=True)
        self.assertEqual(self.current(),latest['publication_id'])
        original['candidate'].active_source.path.write_bytes(b'changed synthetic source')
        with self.assertRaises(ValueError):load_upload(self.state,warnings_acknowledged=True)

    def test_app_reruns_do_not_repeat_etl_and_input_edit_invalidates_results(self):
        from streamlit.testing.v1 import AppTest
        from src.auth.session import SESSION_KEY
        from src.services.admin_upload import prepare_upload
        with patch.dict(os.environ,{'BI_BMT_REFERENCE_FILE':str(self.ref),'BI_BMT_UPLOAD_DIR':str(self.root/'ui-uploads')}), \
             patch('src.auth.admin_actions.prepare_upload',wraps=prepare_upload) as prepare:
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=20)
            app.session_state[SESSION_KEY]=self.state[SESSION_KEY]
            app.session_state['admin_draft']={**metadata(),'upload':('ui.xlsx',workbook_bytes())}
            app.run();self.assertFalse(app.exception)
            app.button(key='admin_validate').click().run();self.assertFalse(app.exception)
            self.assertEqual(prepare.call_count,1)
            app.run();self.assertEqual(prepare.call_count,1)
            app.checkbox(key='admin_warning_ack').check().run();self.assertEqual(prepare.call_count,1)
            app.button(key='admin_load').click().run();self.assertFalse(app.exception)
            app.button(key='admin_preview').click().run();self.assertFalse(app.exception)
            self.assertEqual(prepare.call_count,1)
            self.assertIn('preview',app.session_state['admin_workflow'])
            app.button(key='admin_change_report').click().run()
            app.text_input(key='admin_report_name').set_value('Metadata diubah').run()
            self.assertFalse(app.exception)
            self.assertNotIn('candidate',app.session_state['admin_workflow'])
            self.assertNotIn('loaded',app.session_state['admin_workflow'])
            self.assertNotIn('preview',app.session_state['admin_workflow'])
            self.assertEqual(prepare.call_count,1)

    def test_failed_validation_never_writes_to_upload_storage_until_load(self):
        from src.auth.admin_actions import load_upload
        upload_dir=self.root/'deferred-uploads'
        from src.auth.admin_actions import validate_upload
        values=metadata();values['report_name']+=' '+uuid.uuid4().hex[:8]
        # Blocking upload (duplicate account) leaves upload_dir absent/empty.
        blocked=validate_upload(self.state,'dup.xlsx',workbook_bytes(duplicate=True),values,reference_path=self.ref,storage_root=upload_dir)
        self.assertFalse(blocked['valid'])
        self.assertFalse(upload_dir.exists() and any(upload_dir.rglob('*')))

        # Valid upload also stays in memory until explicit load_upload().
        valid_values=metadata();valid_values['report_name']+=' '+uuid.uuid4().hex[:8]
        valid=validate_upload(self.state,'clean.xlsx',self._distinct_workbook('88.50'),valid_values,reference_path=self.ref,storage_root=upload_dir)
        self.assertTrue(valid['valid'])
        self.assertFalse(upload_dir.exists() and any(upload_dir.rglob('*')))

        # Unacknowledged warnings still reject before touching disk.
        with self.assertRaises(ValueError):
            load_upload(self.state,warnings_acknowledged=False)
        self.assertFalse(upload_dir.exists() and any(upload_dir.rglob('*')))

        # Explicit load_upload materializes the validated source into upload_dir.
        stored=load_upload(self.state,warnings_acknowledged=True)
        self.assertGreater(stored.dataset_version_id,0)
        self.assertTrue(any(upload_dir.rglob('clean.xlsx')))
