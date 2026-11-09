"""Presentation contracts: filtered aggregates, complete private-safe details."""
from decimal import Decimal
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
        for text in ('PB-000004-000021','Rp100,00','Rp0,00','Rp120,00','—','anomali','Tanggal realisasi','Jatuh tempo kontrak'):
            self.assertIn(text,html)
        self.assertNotIn('rekening asli',html)

    def test_table_preserves_every_column_and_anonymous_action(self):
        from src.ui.executive.monitoring import table_html
        html=table_html(self.result())
        for text in ('Kode Pembiayaan','Marketing','Kolektibilitas','Outstanding','Tunggakan Pokok','Jatuh Tempo','Alasan Ditinjau','Aksi'):
            self.assertIn(text,html)
        self.assertIn('data-detail="PB-000004-000021"',html)
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;',html)


if __name__=='__main__':unittest.main()
