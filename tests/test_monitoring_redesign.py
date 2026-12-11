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
        for text in ('PB-000004-000021', 'Sisa pokok Rp100. Tidak ada tunggakan pokok tercatat.', 'Rp120',
                     'Tanggal tidak valid pada laporan', 'Tanggal posisi belum dikonfirmasi'):
            self.assertIn(text,html)
        self.assertNotIn('Rp120,00', html)
        for text in ('Angsuran pokok per periode', 'Tunggakan denda', 'Konteks sumber', 'Saldo/status', 'SQLRESULT'):
            self.assertNotIn(text, html)
        self.assertNotIn('rekening asli',html)

    def test_overdue_badge_preserves_collectibility_and_detail_age(self):
        from src.ui.executive.monitoring import detail_html, table_html
        result = self.result()
        self.assertNotIn('Lewat jatuh tempo', table_html(result))
        result['detail'].update(maturity_date=date(2018, 7, 21),
                                maturity_overdue_days=2925, maturity_aging='late_more',
                                date_anomaly=False)
        for scope in ('all', 'review'):
            with self.subTest(scope=scope):
                result['filters']['scope'] = scope
                table = table_html(result)
                headers = re.findall(r'<th scope="col">([^<]*)</th>', table)
                cells = re.findall(r'<td>(.*?)</td>', table)
                rendered = dict(zip(headers, cells, strict=True))
                self.assertIn('Kurang Lancar', rendered['Kolektibilitas'])
                self.assertNotIn('Lewat jatuh tempo', rendered['Kolektibilitas'])
                self.assertIn('21-07-2018', rendered['Jatuh tempo kontrak'])
                self.assertIn('Lewat jatuh tempo', rendered['Jatuh tempo kontrak'])
        self.assertNotIn('Kontrak telah lewat jatuh tempo', detail_html(result))
        result['publication'].update(position_date=date(2026, 7, 24), position_date_status='confirmed')
        detail = detail_html(result)
        self.assertIn('Tanggal posisi: 24 Juli 2026', detail)
        self.assertEqual(detail.count('Kontrak telah lewat jatuh tempo 2.925 hari'), 1)
        self.assertNotIn('pm-maturity-badge', detail)

    def test_table_preserves_every_column_and_anonymous_action(self):
        from src.ui.executive.monitoring import table_html
        html=table_html(self.result())
        for text in ('Kode Pembiayaan','Marketing','Kolektibilitas','Sisa pokok','Tunggakan Pokok','Jatuh tempo kontrak','Alasan Ditinjau','Aksi'):
            self.assertIn(text,html)
        self.assertIn('data-detail="PB-000004-000021"',html)
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;',html)

    def test_review_table_has_arrears_as_only_nominal(self):
        from src.ui.executive.monitoring import table_html
        result = self.result()
        result['filters']['scope'] = 'review'
        html = table_html(result)
        self.assertNotIn('Sisa pokok', html)
        self.assertNotIn('Rp100', html)
        for text in ('Tunggakan pokok', 'Rp20', 'Kurang Lancar', 'Alasan Ditinjau', 'data-detail'):
            self.assertIn(text, html)
        self.assertNotIn('Rp20,00', html)
        result['detail']['overdue_principal'] = Decimal('20.75')
        self.assertIn('Rp20,75', table_html(result))
        result['rows'] = []
        self.assertIn('colspan="7"', table_html(result))

    def test_detail_hides_raw_codes_and_tenor_without_verified_unit(self):
        from src.ui.executive.monitoring import detail_html
        result = self.result()
        result['detail'].update(
            financing_type_code='301',
            contract_type_code='1',
            recorded_tenor=Decimal('36.00'),
        )
        html = detail_html(result)
        for hidden_text in ('kode sumber', '<dd>301</dd>', '<dd>1</dd>', '<dd>B</dd>', 'Tenor', '36 bulan'):
            self.assertNotIn(hidden_text, html)

    def test_profile_badge_is_under_financing_code_and_does_not_replace_reason(self):
        from src.ui.executive.monitoring import detail_html, table_html

        result = self.result()
        result['filters']['scope'] = 'review'
        result['detail']['priority_segment_key'] = 'major_priority'
        result['detail']['collectibility_code'] = 'D'
        result['detail']['collectibility_label'] = 'D'
        result['detail']['priority_segment_label'] = 'Tunggakan besar'
        result['detail']['review_reason'] = 'Tunggakan pokok tercatat; Kolektibilitas D'
        table = table_html(result)
        cells = dict(zip(re.findall(r'<th scope="col">([^<]*)</th>', table),
                         re.findall(r'<td>(.*?)</td>', table), strict=True))
        self.assertIn('<code>PB-000004-000021</code><span class="pm-seg-badge">Tunggakan besar',
                      cells['Kode Pembiayaan'])
        self.assertEqual(cells['Alasan Ditinjau'], 'Ada tunggakan pokok; kolektibilitas Diragukan')
        detail = detail_html(result)
        self.assertEqual(detail.count('Tunggakan besar'), 1)
        self.assertIn('Ada tunggakan pokok; kolektibilitas Diragukan', detail)
        self.assertNotIn('memenuhi kriteria peninjauan', detail)

        # Contract outside review list has no segment badge in table or detail.
        result['detail']['priority_segment_key'] = None
        result['detail']['priority_segment_label'] = None
        result['detail']['review_reason'] = 'Tidak memenuhi kriteria Perlu Ditinjau; cakupan semua pembiayaan'
        self.assertNotIn('pm-seg-badge', table_html(result))
        self.assertNotIn('pm-seg-badge', detail_html(result))
        self.assertNotIn('Profil tunggakan', detail_html(result))
        self.assertNotIn('Alasan ditinjau', detail_html(result))

    def test_three_profile_cards_use_matching_arrears_and_show_selection(self):
        from src.ui.executive.monitoring import segment_profile_html

        profile = dict(contracts=4, overdue_principal=Decimal('100'),
                       groups={'major_priority': dict(contracts=1, overdue_principal=Decimal('48')),
                               'moderate_severe': dict(contracts=0, overdue_principal=Decimal('0')),
                               'partial': dict(contracts=2, overdue_principal=Decimal('32'))})
        html = segment_profile_html(profile, 'partial')
        self.assertEqual(html.count('class="pm-profile-card"'), 3)
        self.assertEqual(html.count('aria-pressed="true"'), 1)
        self.assertNotIn('pm-profile-active-tag', html)
        self.assertNotIn('Lihat semua', html)
        self.assertNotIn('pm-profile-all', html)
        self.assertIn('data-segment="partial" aria-pressed="true"', html)
        self.assertIn('Tunggakan kecil–menengah', html)
        self.assertIn('Tunggakan sebagian', html)
        self.assertNotIn('Tunggakan parsial', html)
        self.assertEqual(html.count('Mayoritas/seluruh saldo menunggak'), 2)
        self.assertEqual(html.count('Sebagian kecil saldo menunggak'), 1)
        self.assertIn('1 kontrak · 48,00% dari total tunggakan', html)
        self.assertIn('2 kontrak · 32,00% dari total tunggakan', html)
        self.assertIn('0 kontrak · 0,00% dari total tunggakan', html)
        self.assertIn('>Rp0<', html)
        self.assertNotIn('Rp0,00', html)
        self.assertIn('Porsi tidak tersedia', segment_profile_html(dict(profile, overdue_principal=0), 'all'))
        self.assertIn('belum tersedia', segment_profile_html(None, 'all'))

    def test_balance_detail_html_formats_four_rows_zero_denominator_and_fractional_cents(self):
        from src.ui.executive.monitoring import balance_detail_html

        row = dict(
            outstanding_principal=Decimal('27500000.00'),
            overdue_principal=Decimal('27500000.00'),
            remaining_margin=Decimal('9900000.00'),
            source_installment_principal=None,
        )
        html = balance_detail_html(row)
        for text in ('Sisa pokok', 'Rp27.500.000', 'Tunggakan pokok', 'Porsi tunggakan', '100,00%',
                     'Sisa margin', 'Rp9.900.000', 'margin kontrak yang belum terbayar'):
            self.assertIn(text, html)
        self.assertNotIn(',00', html.replace('100,00%', ''))
        self.assertNotIn('Angsuran pokok per periode', html)

        # Zero outstanding -> safe dash for proportion; optional installment & non-zero cents preserved.
        row_edge = dict(
            outstanding_principal=Decimal('0'),
            overdue_principal=Decimal('0'),
            remaining_margin=Decimal('150.50'),
            source_installment_principal=Decimal('15.25'),
        )
        edge_html = balance_detail_html(row_edge)
        self.assertIn('<dt>Porsi tunggakan</dt><dd>—</dd>', edge_html)
        self.assertIn('Rp150,50', edge_html)
        self.assertIn('Angsuran pokok per periode', edge_html)
        self.assertIn('Rp15,25', edge_html)

    def test_principal_summary_compares_unrounded_values_and_preserves_missing(self):
        from src.ui.executive.monitoring import detail_html
        cases = (
            ('27500000', '27500000', 'Seluruh sisa pokok Rp27.500.000 sudah menunggak.'),
            ('27000000', '4000000', 'Dari sisa pokok Rp27.000.000, Rp4.000.000 sudah menunggak.'),
            ('0', '0', 'Sisa pokok dan tunggakan pokok tercatat Rp0.'),
            ('100', None, 'Sisa pokok Rp100. Tunggakan pokok belum tersedia.'),
            (None, '0', 'Sisa pokok belum tersedia. Tunggakan pokok Rp0.'),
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
