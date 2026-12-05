"""Published monitoring list/detail, one read-only snapshot per request."""
from datetime import date
import re
from decimal import Decimal
from src.database.active_portfolio import current_active_publication
from src.database.active_kpis import _validate_id, _dashboard_context, KPIDataError
from src.database.connection import get_connection
from src.database.active_review import financing_code, review_reason
from src.services.maturity import (
    RANGES, STATUS_FILTERS, VALID_MATURITY, classify, confirmed_position, sql_scope, sql_status_scope,
)
from src.services.review_criteria import REVIEW_PREDICATE

ORDERS = {
    'arrears_desc':'f.overdue_principal DESC,f.outstanding_principal DESC,f.active_fact_id ASC',
    'outstanding_desc':'f.outstanding_principal DESC,f.overdue_principal DESC,f.active_fact_id ASC',
    'maturity_asc':f'({VALID_MATURITY} IS NULL) ASC,{VALID_MATURITY} ASC,f.overdue_principal DESC,f.active_fact_id ASC',
    'maturity_desc':f'({VALID_MATURITY} IS NULL) ASC,{VALID_MATURITY} DESC,f.overdue_principal DESC,f.active_fact_id ASC',
}
CATEGORY = "CASE WHEN c.collectibility_code IN ('L','KL','D','M') THEN c.collectibility_code ELSE 'UNKNOWN' END"
JOINS = """FROM fact_pembiayaan_aktif f
 LEFT JOIN dim_marketing m ON f.marketing_id=m.marketing_id
 LEFT JOIN dim_sektor s ON f.sector_id=s.sector_id
 LEFT JOIN dim_kolektibilitas c ON f.collectibility_id=c.collectibility_id
 LEFT JOIN dim_tanggal t ON f.maturity_date_key=t.date_key
 LEFT JOIN dim_tanggal r ON f.realization_date_key=r.date_key"""
FIELDS = """f.active_fact_id,f.marketing_id,f.sector_id,m.marketing_name,s.sector_name,
 f.original_principal,f.outstanding_principal,f.overdue_principal,
 f.remaining_margin,f.recorded_tenor,f.installment_unit_code,f.contract_type_code,
 f.financing_type_code,f.financing_subtype_code,f.contract_duration_days,f.model_input_status,
 t.full_date AS maturity_date,r.full_date AS realization_date,
 f.source_sheet,f.source_row_number,c.collectibility_name AS collectibility_label,""" + CATEGORY + " AS collectibility_code"


def _row(row, publication):
    row['financing_code'] = financing_code(publication['dataset_version_id'], row.pop('active_fact_id'))
    row['review_reason'] = review_reason(row['overdue_principal'], row['collectibility_code'])
    maturity, realization = row['maturity_date'], row['realization_date']
    row['date_anomaly'] = maturity is not None and (
        type(maturity) is not date or (type(realization) is date and maturity < realization)
    )
    if row['date_anomaly']:
        row['maturity_date'] = None
        row['contract_duration_days'] = None
    row['maturity_overdue_days'] = row['maturity_aging'] = None
    if row['maturity_date'] is not None and confirmed_position(publication):
        position = publication['position_date']
        if maturity < position:
            row['maturity_overdue_days'] = (position - maturity).days
            _, row['maturity_aging'] = classify(maturity, position)
    return row


def get_monitoring(*, marketing_id=None, sector_id=None, scope='review', collectibility=None,
                   condition='all', search='', sort='arrears_desc', page=1, page_size=10,
                   detail_code=None, expected_publication_id=None, maturity_group=None, maturity_status=None,
                   nominal_group=None, concentration_dimension=None, concentration_group=None,
                   connection_factory=get_connection):
    for value in (marketing_id,sector_id):_validate_id(value)
    _validate_id(expected_publication_id)
    concentration_clause=None
    if concentration_dimension is not None or concentration_group is not None:
        from src.services.concentration_groups import sql_group_scope
        if expected_publication_id is None:raise ValueError('Kelompok Konsentrasi memerlukan publikasi terkait.')
        concentration_clause,concentration_values=sql_group_scope(concentration_dimension,concentration_group)
    nominal_clause=None
    if nominal_group is not None:
        from src.services.concentration_groups import sql_group_scope
        nominal_clause,nominal_values=sql_group_scope('nominal',nominal_group)
    if maturity_group is not None and (not isinstance(maturity_group,str) or maturity_group not in RANGES or expected_publication_id is None):
        raise ValueError('Filter jatuh tempo memerlukan kelompok dan publikasi terkait.')
    if maturity_status is not None and (
        maturity_group is not None or not isinstance(maturity_status, str) or maturity_status not in STATUS_FILTERS
    ):
        raise ValueError('Status jatuh tempo tidak valid.')
    if scope not in {'review','all'} or condition not in {'all','arrears','no_arrears'}:
        raise ValueError('Cakupan tidak dikenali.')
    if (collectibility is not None and (not isinstance(collectibility, str) or not 0 < len(collectibility) <= 64)
            or sort not in ORDERS):
        raise ValueError('Pilihan tidak dikenali.')
    if isinstance(page,bool) or not isinstance(page,int) or page<1 or page>10**9 or page_size not in {5,10,25,50}:
        raise ValueError('Pagination tidak valid.')
    if not isinstance(search,str) or len(search)>64:raise ValueError('Kode pencarian terlalu panjang.')
    match = re.fullmatch(r'PB-([0-9]{6,20})-([0-9]{6,20})', detail_code) if isinstance(detail_code,str) else None
    if detail_code is not None and (not match or detail_code != financing_code(int(match[1]),int(match[2]))):
        raise ValueError('Kode detail tidak valid.')
    if match and (int(match[1])>18446744073709551615 or int(match[2])>18446744073709551615):
        raise ValueError('Kode detail tidak valid.')
    filters = dict(marketing_id=marketing_id,sector_id=sector_id,scope=scope,collectibility=collectibility,
                   condition=condition,search=search.strip().upper(),sort=sort)
    if maturity_group is not None:filters['maturity_group']=maturity_group
    if maturity_status is not None:filters['maturity_status']=maturity_status
    if nominal_group is not None:filters['nominal_group']=nominal_group
    if concentration_clause is not None:
        filters.update(concentration_dimension=concentration_dimension,concentration_group=concentration_group)
    result = dict(publication=None,filters=filters,status='no_publication',context={'marketing':[],'sectors':[],'collectibility':[]},
                  summary=dict(contracts=0,contracts_with_arrears=0,npf_contracts=0,
                               outstanding_principal=Decimal('0.00'),overdue_principal=Decimal('0.00')),
                  rows=[],page=1,pages=1,page_size=page_size,detail=None,detail_status=None)
    conn=connection_factory()
    try:
        conn.rollback()
        with conn.cursor() as cursor:
            cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
            cursor.execute('START TRANSACTION READ ONLY')
            publication=current_active_publication(cursor)
            result['publication']=publication
            if not publication:return result
            if expected_publication_id is not None and expected_publication_id!=publication['publication_id']:
                result['status']='stale_scope'
                return result
            dataset,reference=publication['dataset_version_id'],publication['reference_dataset_version_id']
            result['context']=_dashboard_context(cursor,publication)
            cursor.execute("""SELECT collectibility_code AS id, collectibility_name AS label
                              FROM dim_kolektibilitas ORDER BY display_order, collectibility_id""")
            result['context']['collectibility'] = list(cursor.fetchall())
            if collectibility not in {None, 'NPF', *(option['id'] for option in result['context']['collectibility'])}:
                raise ValueError('Kolektibilitas tidak dikenali.')
            where=['f.dataset_version_id=%s'];params=[dataset]
            if concentration_clause is not None:
                where.append('('+concentration_clause+')');params.extend(concentration_values)
                # Decode the label with the exact same grouping rules; no Excel/query rerun.
                from src.services.concentration_groups import DIMENSIONS,group_identity,NOMINAL_LABELS
                if concentration_dimension=='sector':
                    entry=next((x for x in result['context']['sectors'] if str(x['id'])==concentration_group),None)
                    label=(entry['label'] if entry else None) or 'Tidak diketahui'
                elif concentration_dimension=='nominal':label=NOMINAL_LABELS[concentration_group]
                else:
                    import json
                    unit,tenor=json.loads(concentration_group)
                    label=group_identity(dict(recorded_tenor=tenor,installment_unit_code=unit),'tenor')[1]
                result['concentration_scope']=dict(dimension=concentration_dimension,key=concentration_group,
                    label=DIMENSIONS[concentration_dimension]+': '+label)
            if nominal_clause is not None and not (concentration_dimension=='nominal' and concentration_group==nominal_group):
                where.append('('+nominal_clause+')');params.extend(nominal_values)
            if maturity_group is not None or maturity_status is not None:
                if not confirmed_position(publication):
                    result['status']='position_unconfirmed'
                    result['summary']=dict.fromkeys(result['summary'])
                    return result
                position = publication['position_date']
                if maturity_group is not None:
                    clause, values = sql_scope(maturity_group, position)
                    result['maturity_scope'] = dict(key=maturity_group, label=RANGES[maturity_group][0], position_date=position)
                else:
                    clause, values = sql_status_scope(maturity_status, position)
                where.append(clause);params.extend(values)
            if scope=='review':where.append(REVIEW_PREDICATE)
            for column,value in (('marketing_id',marketing_id),('sector_id',sector_id)):
                if value is not None:where.append('f.'+column+'=%s');params.append(value)
            if collectibility=='NPF':where.append("c.collectibility_code IN ('KL','D','M')")
            elif collectibility=='UNKNOWN':where.append(CATEGORY+"='UNKNOWN'")
            elif collectibility is not None:where.append('c.collectibility_code=%s');params.append(collectibility)
            if condition=='arrears':where.append('f.overdue_principal>0')
            elif condition=='no_arrears':where.append('f.overdue_principal=0')
            if filters['search']:
                where.append("LOCATE(%s,CONCAT('PB-',%s,'-',LPAD(CAST(f.active_fact_id AS CHAR),GREATEST(6,CHAR_LENGTH(CAST(f.active_fact_id AS CHAR))),'0')))>0")
                params.extend((filters['search'],f'{dataset:06d}'))
            sql=JOINS+' WHERE '+' AND '.join(where)
            cursor.execute("""SELECT COUNT(*) AS contracts,COALESCE(SUM(f.overdue_principal>0),0) AS contracts_with_arrears,
              COALESCE(SUM(c.collectibility_code IN ('KL','D','M')),0) AS npf_contracts,
              COALESCE(SUM(f.outstanding_principal),0) AS outstanding_principal,
              COALESCE(SUM(f.overdue_principal),0) AS overdue_principal,
              COALESCE(SUM(m.reference_dataset_version_id IS NULL OR s.reference_dataset_version_id IS NULL
              OR m.reference_dataset_version_id<>%s OR s.reference_dataset_version_id<>%s),0) AS invalid_reference """+sql,
                           (reference,reference,*params))
            summary=cursor.fetchone()
            if summary.pop('invalid_reference'):raise KPIDataError('Kamus tidak sesuai publikasi.')
            for name in ('contracts','contracts_with_arrears','npf_contracts'):summary[name]=int(summary[name])
            result['summary']=summary
            result['status']='available' if summary['contracts'] else 'empty_selection'
            result['pages']=max(1,(summary['contracts']+page_size-1)//page_size)
            result['page']=min(page,result['pages'])
            cursor.execute('SELECT '+FIELDS+' '+sql+' ORDER BY '+ORDERS[sort]+' LIMIT %s OFFSET %s',
                           (*params,page_size,(result['page']-1)*page_size))
            result['rows']=[_row(row,publication) for row in cursor.fetchall()]
            if match:
                if int(match[1]) != dataset:result['detail_status']='stale_version'
                else:
                    from src.database.installment_schema import has_installment_column
                    installment_available=has_installment_column(cursor)
                    optional=',f.source_installment_principal' if installment_available else ',NULL AS source_installment_principal'
                    cursor.execute('SELECT '+FIELDS+optional+',f.account_id '+JOINS+''' WHERE f.dataset_version_id=%s AND f.active_fact_id=%s
                      AND m.reference_dataset_version_id=%s AND s.reference_dataset_version_id=%s''',
                                   (dataset,int(match[2]),reference,reference))
                    row=cursor.fetchone()
                    if row is not None:
                        from src.database.principal_deposits import recent_deposits
                        row['installment_storage_available']=installment_available
                        row['recent_deposits']=recent_deposits(cursor,publication,row.pop('account_id'),row['realization_date'])
                    result['detail']=_row(row,publication) if row else None
                    result['detail_status']='available' if row else 'not_found'
            return result
    finally:
        try:conn.rollback()
        finally:conn.close()
