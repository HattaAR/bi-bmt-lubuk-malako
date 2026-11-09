"""Isolated synthetic preprocessing checks; no database or model required."""
from datetime import date, datetime
from decimal import Decimal
import importlib
import unittest

try:
    features=importlib.import_module('src.services.model_features')
except ModuleNotFoundError:
    features=None


def raw(**updates):
    return dict(bi_jangka_waktu=12,jml_pinjaman=1_200_000,bi_margin=1.25,
                tgl_realisasi=date(2024,1,31),tgl_jatuh_tempo=date(2025,1,31),
                saldo_nominatif=999) | updates


class ModelFeaturesTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(features,'Isolated feature transformation has not been implemented')

    def test_six_features_order_types_and_original_principal(self):
        result=features.transform_record(raw())
        self.assertEqual(list(result),['bi_jangka_waktu','jml_pinjaman','bi_margin',
                         'durasi_kontrak_hari','nilai_pinjaman_per_hari_kontrak','hari_per_unit_tenor'])
        self.assertEqual([type(v) for v in result.values()],[int,int,float,int,float,float])
        self.assertEqual(result['jml_pinjaman'],1_200_000)
        self.assertEqual(result['durasi_kontrak_hari'],366)
        self.assertEqual(result['hari_per_unit_tenor'],30.5)
        self.assertAlmostEqual(result['nilai_pinjaman_per_hari_kontrak'],3278.688524590164)
        self.assertEqual(result['bi_margin'],1.25)

    def test_explicit_historical_margin_mapping_only(self):
        record=raw(bi_suku_bunga=2.5);del record['bi_margin']
        self.assertEqual(features.transform_record(record,source_kind='historical')['bi_margin'],2.5)
        with self.assertRaises(features.FeatureValidationError):features.transform_record(record)

    def test_null_zero_negative_and_nonfinite_rejected_without_imputation(self):
        cases=[dict(bi_jangka_waktu=None),dict(jml_pinjaman=None),dict(bi_margin=None),
               dict(bi_jangka_waktu=0),dict(jml_pinjaman=0),dict(bi_margin=-1),
               dict(jml_pinjaman=-1),dict(bi_jangka_waktu=-1),dict(bi_margin=float('nan')),
               dict(bi_margin=float('inf')),dict(jml_pinjaman=Decimal('NaN')),
               dict(bi_jangka_waktu=float('-inf')),dict(bi_jangka_waktu=True)]
        for update in cases:
            with self.subTest(update=update):
                with self.assertRaises(features.FeatureValidationError):features.transform_record(raw(**update))

    def test_integral_decimal_preserved_fractional_integer_fields_rejected(self):
        result=features.transform_record(raw(bi_jangka_waktu=Decimal('12.00'),jml_pinjaman=Decimal('1200000.00'),bi_margin=Decimal('0.015')))
        self.assertEqual(result['bi_margin'],0.015)
        self.assertEqual(result['jml_pinjaman'],1200000)
        for update in [dict(bi_jangka_waktu=12.5),dict(jml_pinjaman=Decimal('1200.01')),dict(jml_pinjaman=2**63)]:
            with self.assertRaises(features.FeatureValidationError):features.transform_record(raw(**update))

    def test_calendar_dates_zero_negative_duration_and_ineligible_status(self):
        result=features.transform_record(raw(tgl_realisasi='2024-02-29',tgl_jatuh_tempo='2025-02-28'))
        self.assertEqual(result['durasi_kontrak_hari'],365)
        for update in [dict(tgl_realisasi=None),dict(tgl_jatuh_tempo='2024-02-30'),
                       dict(tgl_jatuh_tempo='2024-01-31'),dict(tgl_jatuh_tempo='1985-06-25'),
                       dict(tgl_jatuh_tempo='01/02/2025'),dict(tgl_jatuh_tempo=45000),
                       dict(tgl_jatuh_tempo=datetime(2025,1,31,12)),dict(model_input_status='ineligible')]:
            with self.subTest(update=update):
                with self.assertRaises(features.FeatureValidationError):features.transform_record(raw(**update))

    def test_unambiguous_dayfirst_and_month_name_dates(self):
        result=features.transform_record(raw(tgl_realisasi='31-Jan-2024',tgl_jatuh_tempo='31/01/2025'))
        self.assertEqual(result['durasi_kontrak_hari'],366)

    def test_ambiguous_date_retains_explicit_reason(self):
        with self.assertRaises(features.FeatureValidationError) as raised:
            features.transform_record(raw(tgl_jatuh_tempo='01/02/2025'))
        self.assertEqual(raised.exception.reason,'ambiguous_date')

    def test_tenor_300_not_automatically_excluded_or_clipped(self):
        result=features.transform_record(raw(bi_jangka_waktu=300))
        self.assertEqual(result['bi_jangka_waktu'],300)
        self.assertEqual(result['hari_per_unit_tenor'],1.22)


if __name__=='__main__':unittest.main(verbosity=2)
