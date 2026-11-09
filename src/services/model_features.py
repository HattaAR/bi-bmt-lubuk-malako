"""Six-feature preprocessing, intentionally disconnected from UI and scoring.

Specification: supplied export metadata, user confirmation 4 November 2026.
Colab parity is a separate verification; no imputation, clipping or scaling.
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import math
import re

FEATURES=('bi_jangka_waktu','jml_pinjaman','bi_margin','durasi_kontrak_hari',
          'nilai_pinjaman_per_hari_kontrak','hari_per_unit_tenor')
DTYPES=dict(zip(FEATURES,('int64','int64','float64','int64','float64','float64')))
PREPROCESSING_VERSION='lightgbm-six-v1-user-confirmed-20261104'
MONTHS={name:i for i,name in enumerate(('jan','feb','mar','apr','may','jun',
                                      'jul','aug','sep','oct','nov','dec'),1)}


class FeatureValidationError(ValueError):
    """Only field/reason codes; source values and identity never enter errors."""
    def __init__(self,field,reason):
        self.field=field;self.reason=reason
        super().__init__(f'{field}: {reason}')


def _number(value,field,*,integer=False,positive=False):
    if value is None:raise FeatureValidationError(field,'missing')
    if isinstance(value,bool):raise FeatureValidationError(field,'boolean')
    try:number=Decimal(str(value).strip())
    except (InvalidOperation,ValueError):raise FeatureValidationError(field,'invalid_number') from None
    if not number.is_finite():raise FeatureValidationError(field,'nonfinite')
    if number<0 or (positive and number==0):raise FeatureValidationError(field,'must_be_positive' if positive else 'negative')
    if integer:
        if number!=number.to_integral_value():raise FeatureValidationError(field,'fractional_int64')
        if not -(2**63)<=number<2**63:raise FeatureValidationError(field,'int64_overflow')
        return int(number)
    result=float(number)
    if not math.isfinite(result):raise FeatureValidationError(field,'float64_overflow')
    return result


def _date(value,field):
    if value is None or (isinstance(value,datetime) and value!=value):
        raise FeatureValidationError(field,'missing')
    if isinstance(value,datetime):
        if value.tzinfo is not None or value.time()!=datetime.min.time():
            raise FeatureValidationError(field,'non_date_timestamp')
        return value.date()
    if isinstance(value,date):return value
    if value is None:raise FeatureValidationError(field,'missing')
    if not isinstance(value,str):raise FeatureValidationError(field,'explicit_date_required')
    text=value.strip()
    try:
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):return date.fromisoformat(text)
        match=re.fullmatch(r'(\d{1,2})/([0-9]{1,2})/(\d{4})',text)
        if match:
            day,month,year=map(int,match.groups())
            if day!=month and 1<=day<=12 and 1<=month<=12:
                raise FeatureValidationError(field,'ambiguous_date')
            return date(year,month,day)
        match=re.fullmatch(r'(\d{1,2})-([A-Za-z]{3})-(\d{2}|\d{4})',text)
        if match:
            day,month,year=match.groups();year_value=int(year)
            if len(year)==2:year_value+=2000 if year_value<=68 else 1900
            return date(year_value,MONTHS[month.lower()],int(day))
    except FeatureValidationError:
        raise
    except (ValueError,KeyError):
        raise FeatureValidationError(field,'invalid_date') from None
    raise FeatureValidationError(field,'unsupported_date_format')


def transform_record(record,*,source_kind='active'):
    """Return ordered Python numeric values; never reads DB/Excel or predicts.

    Input keys are explicit source column names. Historical margin maps only
    when source_kind='historical'; active never falls back to another source.
    Raw Excel date serials require prior validated extraction, not a guessed epoch.
    """
    if source_kind not in ('active','historical'):raise ValueError('Unsupported source kind')
    if record.get('model_input_status')=='ineligible':
        raise FeatureValidationError('model_input_status','ineligible')
    tenor=_number(record.get('bi_jangka_waktu'),'bi_jangka_waktu',integer=True,positive=True)
    principal=_number(record.get('jml_pinjaman'),'jml_pinjaman',integer=True,positive=True)
    margin_key='bi_margin' if source_kind=='active' else 'bi_suku_bunga'
    margin=_number(record.get(margin_key),margin_key)
    realization=_date(record.get('tgl_realisasi'),'tgl_realisasi')
    maturity=_date(record.get('tgl_jatuh_tempo'),'tgl_jatuh_tempo')
    duration=(maturity-realization).days
    if duration<=0:raise FeatureValidationError('durasi_kontrak_hari','nonpositive_duration')
    values=(tenor,principal,margin,duration,principal/duration,duration/tenor)
    if any(not math.isfinite(float(v)) for v in values):
        raise FeatureValidationError('derived_features','nonfinite')
    return dict(zip(FEATURES,values))


def feature_frame(records,*,source_kind='active'):
    """Construct exact model schema; pandas is required only in the audit env."""
    import pandas as pd
    rows=[transform_record(row,source_kind=source_kind) for row in records]
    return pd.DataFrame(rows,columns=FEATURES).astype(DTYPES)
