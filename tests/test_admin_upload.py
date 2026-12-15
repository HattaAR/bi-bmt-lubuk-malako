"""Synthetic files only: upload boundary, metadata and workflow invalidation."""
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from openpyxl import Workbook

from tests.test_active_candidate import active_row, reference_row


def workbook_bytes(*, duplicate=False, formula=False, anomaly=True):
    row={k:v.value for k,v in active_row(tgl_jatuh_tempo='25-Jun-85' if anomaly else '25-Jun-26').items()}
    if formula:row['saldo_nominatif']='=1+1'
    book=Workbook();sheet=book.active;sheet.title='SQLRESULT'
    sheet.append(list(row));sheet.append(list(row.values()))
    if duplicate:sheet.append(list(row.values()))
    result=BytesIO();book.save(result);return result.getvalue()


def reference_bytes():
    row={k:v.value for k,v in reference_row().items()}
    book=Workbook();sheet=book.active;sheet.title='SQLRESULT1'
    sheet.append(list(row));sheet.append(list(row.values()))
    result=BytesIO();book.save(result);return result.getvalue()


def metadata(**changes):
    return dict(report_name='Laporan sintetis',scope_description='Cakupan sintetis',
                position_date=None,position_unknown=True,export_date=None,
                export_month=None,export_year=None,export_unknown=True,**changes)


class UploadBoundaryTests(unittest.TestCase):
    def test_real_synthetic_xls_reuses_the_same_active_validator(self):
        from tests.synthetic_xls import workbook_bytes as xls_bytes
        from src.etl.active_candidate import prepare_candidate
        from src.services.admin_upload import check_upload
        row={k:v.value for k,v in active_row().items()}
        body=xls_bytes('SQLRESULT',[list(row),list(row.values())])
        self.assertEqual(check_upload('source.xls',body),'source.xls')
        with tempfile.TemporaryDirectory() as directory:
            active=Path(directory)/'source.xls';ref=Path(directory)/'ref.xlsx'
            active.write_bytes(body);ref.write_bytes(reference_bytes())
            candidate=prepare_candidate(active,ref)
            self.assertEqual(candidate.summary['rows'],1)
            self.assertTrue(candidate.rows[0].account_number.startswith('0000'))
            self.assertEqual(candidate.summary['totals']['saldo_nominatif'],Decimal('80.05'))

    def test_xlsx_uses_same_validation_and_keeps_text_decimal_and_anomaly(self):
        from src.etl.active_candidate import prepare_candidate
        with tempfile.TemporaryDirectory() as directory:
            active=Path(directory)/'active.xlsx';ref=Path(directory)/'ref.xlsx'
            active.write_bytes(workbook_bytes());ref.write_bytes(reference_bytes())
            candidate=prepare_candidate(active,ref)
            self.assertEqual(candidate.summary['rows'],1)
            self.assertEqual(candidate.rows[0].money['saldo_nominatif'],Decimal('80.05'))
            self.assertTrue(candidate.rows[0].account_number.startswith('0000'))
            self.assertIsNone(candidate.rows[0].maturity_date)

    def test_formulas_and_bad_signature_are_rejected(self):
        from src.services.admin_upload import check_upload
        for name,body in [('bad.xlsx',b'not Excel'),('formula.xlsx',workbook_bytes(formula=True)),('bad.xls',b'PKfake')]:
            with self.subTest(name=name),self.assertRaises(ValueError):check_upload(name,body)

    def test_size_and_filename_boundary(self):
        from src.services.admin_upload import check_upload,safe_filename,MAX_UPLOAD_BYTES
        self.assertEqual(safe_filename('../../laporan.xlsx'),'laporan.xlsx')
        for name in ('bad.exe','bad\x00.xlsx','CON.xlsx'):
            with self.subTest(name=name),self.assertRaises(ValueError):safe_filename(name)
        with self.assertRaises(ValueError):check_upload('a.xlsx',b'X'*(MAX_UPLOAD_BYTES+1))

    def test_metadata_never_invents_dates_and_rejects_inconsistent_export(self):
        from src.services.admin_upload import normalize_metadata
        result=normalize_metadata(metadata())
        self.assertIsNone(result['position_date']);self.assertIsNone(result['export_date'])
        bad=metadata();bad.update(export_unknown=False,export_month=7,export_year=2026,export_date=date(2026,8,1))
        with self.assertRaises(ValueError):normalize_metadata(bad)
        bad=metadata();bad.update(position_unknown=False)
        with self.assertRaises(ValueError):normalize_metadata(bad)
        bad=metadata();bad.update(export_unknown=False,export_date=date(999,1,1))
        with self.assertRaises(ValueError):normalize_metadata(bad)

    def test_input_change_invalidates_old_candidate_preview_and_acknowledgements(self):
        from src.services.admin_upload import sync_inputs
        state={};sync_inputs(state,'first')
        state['admin_workflow'].update(candidate=object(),preview={'can_publish':True},loaded=object(),stage=3)
        state['admin_warning_ack']=True;state['admin_publish_ack']=True
        sync_inputs(state,'first');self.assertEqual(state['admin_workflow']['stage'],3)
        sync_inputs(state,'changed')
        self.assertEqual(state['admin_workflow']['stage'],1)
        self.assertNotIn('candidate',state['admin_workflow'])
        self.assertFalse(state['admin_warning_ack']);self.assertFalse(state['admin_publish_ack'])

    def test_excel_reader_defusedxml_missing_dimension_cell_limits_and_spoofed_zip(self):
        import re
        from unittest.mock import patch
        from zipfile import ZipFile,ZIP_DEFLATED
        from openpyxl.xml import DEFUSEDXML
        from src.etl import excel_reader
        from tests.synthetic_xls import workbook_bytes as xls_bytes

        # 1. defusedxml must be active in openpyxl.
        self.assertTrue(DEFUSEDXML)

        # 2. XLSX without <dimension> tag must load cleanly without TypeError.
        raw=workbook_bytes()
        stripped=BytesIO()
        with ZipFile(BytesIO(raw)) as zin,ZipFile(stripped,'w',ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data=zin.read(item.filename)
                if item.filename=='xl/worksheets/sheet1.xml':
                    data=re.sub(rb'<dimension[^>]*/>',b'',data)
                zout.writestr(item,data)
        book=excel_reader.open_book(Path('nodim.xlsx'),stripped.getvalue())
        sheet=book.sheet_by_name('SQLRESULT')
        self.assertEqual(sheet.nrows,2)

        # 3. Actual cell counter rejects XLSX without <dimension> when exceeding MAX_CELLS.
        with patch.object(excel_reader,'MAX_CELLS',1):
            book_limited=excel_reader.open_book(Path('nodim.xlsx'),stripped.getvalue())
            with self.assertRaises(ValueError):
                book_limited.sheet_by_name('SQLRESULT')

        # 4. XLS path also enforces MAX_CELLS.
        xls_raw=xls_bytes('SQLRESULT',[['a','b'],['1','2']])
        with patch.object(excel_reader,'MAX_CELLS',2):
            xls_book=excel_reader.open_book(Path('small.xls'),xls_raw)
            with self.assertRaises(ValueError):
                xls_book.sheet_by_name('SQLRESULT')

        # 5. Streaming decompressed byte limit catches oversized payloads even if header metadata is small.
        with patch.object(excel_reader,'MAX_UNCOMPRESSED_BYTES',100):
            with self.assertRaises(ValueError):
                excel_reader.check_container('oversized.xlsx',raw)
