"""Presentation contracts: filtered aggregates, complete private-safe details."""
from datetime import date
from decimal import Decimal
import re
import unittest


class MonitoringRedesignTests(unittest.TestCase):
    def result(self):
        row=dict(financing_code='PB-000004-000021',marketing_name='<script>unsafe</script>',
                 sector_name='Sektor sintetis',collectibility_code='KL',original_principal=Decimal('120'),
                 outstanding_principal=Decimal('100'),overdue_principal=Decimal('20'),
                 remaining_margin=None,financing_type_code=None,contract_type_code=None,
                 realization_date=None,maturity_date=None,recorded_tenor=Decimal('12'),
                 installment_unit_code='B',review_reason='Tunggakan pokok tercatat',date_anomaly=True,
                 source_sheet='SQLRESULT',source_row_number=130)
        return dict(publication=dict(publication_id=1,dataset_version_id=4,reference_dataset_version_id=3,
                    position_date=None,position_date_status='unknown'),filters={},rows=[row],detail=row,page=2,pages=3,page_size=5,
                    summary=dict(contracts=13,outstanding_principal=Decimal('999'),overdue_principal=Decimal('333'),
                                 contracts_with_arrears=7,npf_contracts=6))

    def test_summary_uses_whole_scope_not_page_or_sum_of_overlapping_counts(self):
        from src.ui.executive.monitoring import summary_html
        html=summary_html(self.result())
        for value in ('13 kontrak','Rp999,00','Rp333,00','7 menunggak','6 KL/D/M','tumpang tindih'):
            self.assertIn(value,html)
        self.assertNotIn('14 kontrak',html)

    def test_detail_keeps_zero_missing_and_anomaly_distinct_and_escapes_source(self):
        from src.ui.executive.monitoring import detail_html
        result=self.result();result['detail']['overdue_principal']=Decimal(0)
        html=detail_html(result)
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;',html)
        self.assertNotIn('<script>unsafe',html)
        for text in ('PB-000004-000021','Sisa pokok Rp100. Tidak ada tunggakan pokok tercatat.','Rp120,00','anomali'):
            self.assertIn(text,html)
        for text in ('Angsuran pokok per periode', 'Tunggakan denda', 'Tanggal realisasi'):
            self.assertNotIn(text, html)
        self.assertNotIn('rekening asli',html)

    def test_overdue_badge_preserves_collectibility_and_detail_age(self):
        from src.ui.executive.monitoring import detail_html, table_html
        result = self.result()
        self.assertNotIn('Lewat jatuh tempo', table_html(result))
        result['detail'].update(maturity_date=date(2018, 7, 21),
                                maturity_overdue_days=2925, maturity_aging='late_more',
                                source_installment_principal=Decimal(0))
        for scope in ('all', 'review'):
            with self.subTest(scope=scope):
                result['filters']['scope'] = scope
                table = table_html(result)
                headers = re.findall(r'<th scope="col">([^<]*)</th>', table)
                cells = re.findall(r'<td>(.*?)</td>', table)
                rendered = dict(zip(headers, cells, strict=True))
                self.assertIn('Kurang Lancar', rendered['Kolektibilitas'])
                self.assertNotIn('Lewat jatuh tempo', rendered['Kolektibilitas'])
                self.assertIn('21-07-2018', rendered['Jatuh Tempo'])
                self.assertIn('Lewat jatuh tempo', rendered['Jatuh Tempo'])
        self.assertIn('Lewat jatuh tempo', detail_html(result))
        self.assertIn('Lewat 2.925 hari (&gt;365 hari)', detail_html(result))
        self.assertIn('Angsuran pokok per periode', detail_html(result))
        self.assertIn('Rp0,00', detail_html(result))

    def test_table_preserves_every_column_and_anonymous_action(self):
        from src.ui.executive.monitoring import table_html
        html=table_html(self.result())
        for text in ('Kode Pembiayaan','Marketing','Kolektibilitas','Sisa pokok','Tunggakan Pokok','Jatuh Tempo','Alasan Ditinjau','Aksi'):
            self.assertIn(text,html)
        self.assertIn('data-detail="PB-000004-000021"',html)
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;',html)

    def test_review_table_has_arrears_as_only_nominal(self):
        from src.ui.executive.monitoring import table_html
        result = self.result()
        result['filters']['scope'] = 'review'
        html = table_html(result)
        self.assertNotIn('Sisa pokok', html)
        self.assertNotIn('Rp100,00', html)
        for text in ('Tunggakan pokok', 'Rp20,00', 'Kurang Lancar', 'Alasan Ditinjau', 'data-detail'):
            self.assertIn(text, html)
        result['rows'] = []
        self.assertIn('colspan="7"', table_html(result))

    def test_detail_hides_raw_type_and_akad_codes_and_formats_tenor_cleanly(self):
        from src.ui.executive.monitoring import detail_html
        result = self.result()
        result['detail'].update(
            financing_type_code='301',
            contract_type_code='1',
            recorded_tenor=Decimal('36.00'),
        )
        html = detail_html(result)
        for hidden_text in ('Jenis pembiayaan (kode sumber)', 'Akad (kode sumber)', '<dd>301</dd>', '<dd>1</dd>'):
            self.assertNotIn(hidden_text, html)
        self.assertIn('<dt>Tenor sesuai sumber</dt><dd>36</dd>', html)
        self.assertNotIn('<dd>36,00</dd>', html)
        self.assertIn('<dt>Satuan periode (kode sumber)</dt><dd>B</dd>', html)
        self.assertNotIn('36 bulan', html)

        result['detail']['recorded_tenor'] = Decimal('12.50')
        self.assertIn('<dt>Tenor sesuai sumber</dt><dd>12,5</dd>', detail_html(result))
        result['detail']['recorded_tenor'] = Decimal('12.25')
        self.assertIn('<dt>Tenor sesuai sumber</dt><dd>12,25</dd>', detail_html(result))

    def test_principal_summary_compares_unrounded_values_and_preserves_missing(self):
        from src.ui.executive.monitoring import detail_html
        cases = (
            ('27500000', '27500000', 'Seluruh sisa pokok Rp27.500.000 sudah menunggak.'),
            ('27000000', '4000000', 'Dari sisa pokok Rp27.000.000, Rp4.000.000 sudah menunggak.'),
            ('0', '0', 'Sisa pokok dan tunggakan pokok tercatat Rp0.'),
            ('100', None, 'Sisa pokok Rp100. Tunggakan pokok —.'),
            (None, '0', 'Sisa pokok —. Tunggakan pokok Rp0.'),
            ('100', '120', 'Sisa pokok Rp100. Tunggakan pokok Rp120.'),
            ('100.001', '100.000', 'Dari sisa pokok Rp100'),
        )
        for outstanding, overdue, expected in cases:
            with self.subTest(outstanding=outstanding, overdue=overdue):
                result = self.result()
                result['detail'].update(
                    outstanding_principal=Decimal(outstanding) if outstanding is not None else None,
                    overdue_principal=Decimal(overdue) if overdue is not None else None,
                    remaining_margin=Decimal('777'),
                )
                html = detail_html(result)
                self.assertIn('Kondisi pokok', html)
                self.assertIn(expected, html)
                self.assertNotIn('Rp777', html)


if __name__=='__main__':unittest.main()
