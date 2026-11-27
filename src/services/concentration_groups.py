"""Descriptive groups and shared, parameterized monitoring predicates. No time conversion."""
import json
from collections import defaultdict
from decimal import Decimal, InvalidOperation

DIMENSIONS={'sector':'Sektor ekonomi','tenor':'Tenor tercatat','nominal':'Nominal awal'}
NOMINAL_LABELS={'lt10':'Rp0 ≤ nominal < Rp10 juta','from10to50':'Rp10 juta ≤ nominal ≤ Rp50 juta',
                'gt50':'Nominal > Rp50 juta','unknown':'Nominal tidak diketahui / tidak valid'}


def numeric(value):
    if value is None or isinstance(value,bool):return None
    try:
        result=Decimal(str(value))
        return result if result.is_finite() and result>=0 else None
    except (InvalidOperation,ValueError,TypeError):return None


def _tenor_key(unit,value):
    return json.dumps([unit,value],ensure_ascii=True,separators=(',',':'))


def group_identity(row,dimension):
    if dimension=='sector':
        identifier=row.get('sector_id')
        name=(row.get('sector_name') or '').strip()
        return ('unknown' if identifier is None else str(identifier),name or 'Tidak diketahui')
    if dimension=='nominal':
        value=numeric(row.get('original_principal'))
        key='unknown' if value is None else 'lt10' if value<10000000 else 'from10to50' if value<=50000000 else 'gt50'
        return key,NOMINAL_LABELS[key]
    if dimension=='tenor':
        value=numeric(row.get('recorded_tenor'))
        token=format(value.normalize(),'f') if value is not None and value>0 else None
        unit=str(row.get('installment_unit_code') or '').strip(' ')
        label=('Tenor tercatat '+token.replace('.',',') if token is not None else 'Tenor tidak diketahui / tidak valid')
        return _tenor_key(unit,token),label+' · kode periode '+(unit or 'tidak diketahui')
    raise ValueError('Dimensi tidak tersedia.')


def sql_group_scope(dimension,key):
    """Whitelist canonical keys; values are bound, never interpolated into SQL."""
    if not isinstance(key,str) or len(key)>256:raise ValueError('Kelompok tidak valid.')
    if dimension=='sector':
        if key=='unknown':return 'f.sector_id IS NULL',[]
        if not key.isascii() or not key.isdecimal() or str(int(key))!=key or not 0<int(key)<=18446744073709551615:
            raise ValueError('Kelompok sektor tidak valid.')
        return 'f.sector_id=%s',[int(key)]
    if dimension=='nominal':
        clauses={'lt10':('f.original_principal>=0 AND f.original_principal<%s',[10000000]),
                 'from10to50':('f.original_principal>=%s AND f.original_principal<=%s',[10000000,50000000]),
                 'gt50':('f.original_principal>%s',[50000000]),
                 'unknown':('(f.original_principal IS NULL OR f.original_principal<0)',[])}
        if key not in clauses:raise ValueError('Kelompok nominal tidak valid.')
        return clauses[key]
    if dimension=='tenor':
        try:
            parts=json.loads(key)
            if not isinstance(parts,list) or len(parts)!=2:raise ValueError()
            unit,value=parts
            if not isinstance(unit,str) or len(unit)>64 or unit!=unit.strip(' '):raise ValueError()
            if value is not None and (not isinstance(value,str) or numeric(value) is None or numeric(value)<=0):raise ValueError()
            canonical=format(numeric(value).normalize(),'f') if value is not None else None
            if key!=_tenor_key(unit,canonical):raise ValueError()
        except (ValueError,TypeError,InvalidOperation):raise ValueError('Kelompok tenor tidak valid.') from None
        # BINARY preserves distinct unverified source codes on case-insensitive DBs.
        prefix="BINARY TRIM(COALESCE(f.installment_unit_code,''))=BINARY %s AND "
        if value is None:return prefix+'(f.recorded_tenor IS NULL OR f.recorded_tenor<=0)',[unit]
        return prefix+'f.recorded_tenor=%s',[unit,numeric(value)]
    raise ValueError('Dimensi tidak tersedia.')


def _aggregate(rows):
    result=dict(contracts=len(rows))
    for field,missing in (('outstanding_principal','invalid_outstanding_records'),('overdue_principal','invalid_arrears_records')):
        values=[numeric(row.get(field)) for row in rows]
        result[missing]=sum(v is None for v in values)
        result[field]=None if result[missing] else sum(values,Decimal(0))
    return result


def _ratio(numerator,denominator):
    return numerator/denominator*100 if numerator is not None and denominator is not None and denominator>0 else None


def summarize(rows):
    totals=_aggregate(rows);dimensions={}
    for dimension in DIMENSIONS:
        grouped=defaultdict(list);labels={}
        for row in rows:
            key,label=group_identity(row,dimension)
            grouped[key].append(row);labels[key]=label
        groups=[]
        for key,items in grouped.items():
            group=dict(key=key,label=labels[key],**_aggregate(items))
            group['outstanding_share_percent']=_ratio(group['outstanding_principal'],totals['outstanding_principal'])
            group['arrears_contribution_percent']=_ratio(group['overdue_principal'],totals['overdue_principal'])
            group['arrears_ratio_percent']=_ratio(group['overdue_principal'],group['outstanding_principal'])
            groups.append(group)
        # Stable descending exposure; never rank as good/bad quality.
        groups.sort(key=lambda g:(g['outstanding_principal'] is None,-(g['outstanding_principal'] or 0),g['label'],g['key']))
        # Distinct IDs with coincident labels must remain independently selectable.
        duplicate_labels={g['label'] for g in groups if sum(x['label']==g['label'] for x in groups)>1}
        for g in groups:
            if g['label'] in duplicate_labels:g['label']+=' · kelompok '+g['key']
        dimensions[dimension]=groups
    return dict(totals=totals,dimensions=dimensions)
