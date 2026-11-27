"""Contract maturity at a confirmed report position; no wall clock or ML input."""
from datetime import date
from decimal import Decimal

GROUPS=(('overdue','Sudah lewat jatuh tempo',None,-1),('due','Jatuh tempo pada tanggal laporan',0,0),
        ('next30','Akan jatuh tempo 1–30 hari',1,30),('next60','Akan jatuh tempo 31–60 hari',31,60),
        ('next90','Akan jatuh tempo 61–90 hari',61,90),('later','Lebih dari 90 hari',91,None))
AGING=(('late_30','Lewat 1–30 hari',-30,-1),('late_60','Lewat 31–60 hari',-60,-31),
       ('late_90','Lewat 61–90 hari',-90,-61),('late_180','Lewat 91–180 hari',-180,-91),
       ('late_365','Lewat 181–365 hari',-365,-181),('late_more','Lewat >365 hari',None,-366))
RANGES={key:(label,low,high) for key,label,low,high in (*GROUPS,*AGING)}
STATUS_FILTERS = {key: RANGES[key] for key in ('overdue', 'due', 'next30')}
STATUS_FILTERS['upcoming'] = ('Belum jatuh tempo', 1, None)
CODES=('L','KL','D','M','UNKNOWN')
VALID_MATURITY = 'CASE WHEN t.full_date<r.full_date THEN NULL ELSE t.full_date END'


def confirmed_position(publication):
    return bool(publication and type(publication.get('position_date')) is date
                and publication.get('position_date_status')=='confirmed')


def _within(delta,low,high):
    return (low is None or delta>=low) and (high is None or delta<=high)


def classify(maturity,position):
    if type(maturity) is not date or type(position) is not date:raise ValueError('Tanggal kalender diperlukan.')
    delta=(maturity-position).days
    group=next(key for key,_,low,high in GROUPS if _within(delta,low,high))
    aging=next((key for key,_,low,high in AGING if _within(delta,low,high)),None)
    return group,aging


def _date_range_sql(bounds, position, conditions, *, date_expression='t.full_date'):
    if type(position) is not date:
        raise ValueError('Tanggal posisi tidak valid.')
    _,low,high=bounds
    args=[]
    for operator,bound in (('>=',low),('<=',high)):
        if bound is not None:
            conditions.append(f'DATEDIFF({date_expression},%s){operator}%s')
            args.extend((position,bound))
    return '('+' AND '.join(conditions)+')',args


def sql_scope(key, position):
    """Published bucket drilldown uses the eligibility rules of Jatuh Tempo."""
    if key not in RANGES:
        raise ValueError('Kelompok jatuh tempo tidak valid.')
    return _date_range_sql(RANGES[key], position, [
        'f.outstanding_principal>0', 'r.full_date IS NOT NULL', 't.full_date IS NOT NULL',
        't.full_date>=r.full_date',
    ])


def sql_status_scope(key, position):
    """Monitoring status describes the contract date independently of the balance."""
    if key not in STATUS_FILTERS:
        raise ValueError('Status jatuh tempo tidak valid.')
    return _date_range_sql(STATUS_FILTERS[key], position, [], date_expression=VALID_MATURITY)


def _group(spec):
    key,label,_,_=spec
    return dict(key=key,label=label,contracts=0,outstanding_principal=Decimal(0),
                categories={code:dict(contracts=0,outstanding_principal=Decimal(0)) for code in CODES})


def _add(group,row):
    group['contracts']+=1;group['outstanding_principal']+=row['outstanding_principal']
    code=row.get('collectibility_code');code=code if code in CODES else 'UNKNOWN'
    group['categories'][code]['contracts']+=1
    group['categories'][code]['outstanding_principal']+=row['outstanding_principal']


def summarize(rows,publication):
    result=dict(status='no_publication' if publication is None else 'position_unconfirmed',groups=[],aging=[],
                coverage=None,exclusions={},reconciliation_passed=None)
    if not confirmed_position(publication):return result
    groups={s[0]:_group(s) for s in GROUPS};aging={s[0]:_group(s) for s in AGING}
    coverage=dict(source_records=len(rows),analyzed_records=0,zero_outstanding_records=0,
        invalid_outstanding_records=0,excluded_date_records=0,known_positive_outstanding=Decimal(0),excluded_date_outstanding=Decimal(0))
    for row in rows:
        amount=row.get('outstanding_principal')
        valid=isinstance(amount,Decimal) and amount.is_finite() and amount>=0
        if valid:valid=(amount*100)==(amount*100).to_integral_value()
        if not valid:coverage['invalid_outstanding_records']+=1;continue
        if amount==0:coverage['zero_outstanding_records']+=1;continue
        coverage['known_positive_outstanding']+=amount
        maturity,realization=row.get('maturity_date'),row.get('realization_date')
        reason=('maturity_missing_or_invalid' if type(maturity) is not date else
                'realization_missing_or_invalid' if type(realization) is not date else
                'maturity_before_realization' if maturity<realization else None)
        if reason:
            coverage['excluded_date_records']+=1;coverage['excluded_date_outstanding']+=amount
            result['exclusions'][reason]=result['exclusions'].get(reason,0)+1
            continue
        key,late=classify(maturity,publication['position_date']);_add(groups[key],row)
        if late:_add(aging[late],row)
        coverage['analyzed_records']+=1
    result.update(coverage=coverage,groups=list(groups.values()),aging=list(aging.values()),
        status='empty_selection' if not rows else 'available' if coverage['analyzed_records'] else 'no_eligible_records')
    result['reconciliation_passed']=(coverage['source_records']==sum(coverage[k] for k in
        ('analyzed_records','zero_outstanding_records','invalid_outstanding_records','excluded_date_records'))
        and sum(g['outstanding_principal'] for g in groups.values())+coverage['excluded_date_outstanding']==coverage['known_positive_outstanding']
        and sum(g['contracts'] for g in aging.values())==groups['overdue']['contracts']
        and sum(g['outstanding_principal'] for g in aging.values())==groups['overdue']['outstanding_principal'])
    if not result['reconciliation_passed']:raise ValueError('Rekonsiliasi kelompok jatuh tempo gagal.')
    return result
