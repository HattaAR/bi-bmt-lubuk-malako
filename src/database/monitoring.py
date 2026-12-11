"""Published monitoring list/detail, one read-only snapshot per request."""
from datetime import date
import re
from decimal import Decimal
from src.database.active_portfolio import current_active_publication
from src.database.active_kpis import FALLBACK_LABEL_SQL, _dashboard_context, _validate_id, KPIDataError
from src.database.connection import get_connection
from src.database.active_review import financing_code, review_reason
from src.services.concentration_groups import NOMINAL_LABELS
from src.services.maturity import (
    RANGES, STATUS_FILTERS, VALID_MATURITY, classify, confirmed_position, sql_scope, sql_status_scope,
)
from src.services.review_criteria import REVIEW_PREDICATE
from src.services.segmentation import SEGMENT_KEYS, SEGMENT_LABELS, segment_review_contracts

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


def _row(row, publication, segment_assignments=None):
    fact_id = row.pop('active_fact_id')
    row['financing_code'] = financing_code(publication['dataset_version_id'], fact_id)
    row['review_reason'] = review_reason(row['overdue_principal'], row['collectibility_code'])
    seg_key = (segment_assignments or {}).get(fact_id)
    row['priority_segment_key'] = seg_key
    row['priority_segment_label'] = SEGMENT_LABELS.get(seg_key)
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


_NOMINAL_ORDER = ('lt10', 'from10to50', 'gt50', 'unknown')
_CONDITION_ORDER = ('arrears', 'no_arrears')


def _monitoring_context(cursor, publication, scope):
    """Return data-driven filter options (>0 contracts) for the active publication and tab only."""
    dataset = publication['dataset_version_id']
    scope_sql = ' AND ' + REVIEW_PREDICATE if scope == 'review' else ''
    context = _dashboard_context(cursor, publication, scope=scope)

    cursor.execute("SELECT collectibility_code FROM dim_kolektibilitas")
    valid_collectibilities = {row['collectibility_code'] for row in cursor.fetchall()}

    cursor.execute(
        f"""SELECT c.collectibility_code AS id, c.collectibility_name AS label
            FROM fact_pembiayaan_aktif f
            JOIN dim_kolektibilitas c ON f.collectibility_id=c.collectibility_id
            WHERE f.dataset_version_id=%s{scope_sql}
            GROUP BY c.collectibility_id, c.collectibility_code, c.collectibility_name, c.display_order
            ORDER BY (c.collectibility_code NOT IN ('L','KL','D','M')
                      OR LOWER(TRIM(COALESCE(c.collectibility_name,''))) IN {FALLBACK_LABEL_SQL}) ASC,
                     c.display_order ASC, c.collectibility_id ASC""",
        (dataset,),
    )
    collectibility = list(cursor.fetchall())

    has_position = confirmed_position(publication)
    if has_position:
        position = publication['position_date']
        mat_select = (
            f", COALESCE(SUM(DATEDIFF({VALID_MATURITY},%s)<=-1),0) AS mat_overdue"
            f", COALESCE(SUM(DATEDIFF({VALID_MATURITY},%s)=0),0) AS mat_due"
            f", COALESCE(SUM(DATEDIFF({VALID_MATURITY},%s) BETWEEN 1 AND 30),0) AS mat_next30"
            f", COALESCE(SUM(DATEDIFF({VALID_MATURITY},%s)>=1),0) AS mat_upcoming"
        )
        mat_joins = (" LEFT JOIN dim_tanggal t ON f.maturity_date_key=t.date_key"
                     " LEFT JOIN dim_tanggal r ON f.realization_date_key=r.date_key")
        agg_params = (position, position, position, position, dataset)
    else:
        mat_select = ''
        mat_joins = ''
        agg_params = (dataset,)

    cursor.execute(
        f"""SELECT
              COALESCE(SUM(f.original_principal>=0 AND f.original_principal<10000000),0) AS nom_lt10,
              COALESCE(SUM(f.original_principal>=10000000 AND f.original_principal<=50000000),0) AS nom_from10to50,
              COALESCE(SUM(f.original_principal>50000000),0) AS nom_gt50,
              COALESCE(SUM(f.original_principal IS NULL OR f.original_principal<0),0) AS nom_unknown,
              COALESCE(SUM(f.overdue_principal>0),0) AS cond_arrears,
              COALESCE(SUM(f.overdue_principal=0),0) AS cond_no_arrears{mat_select}
            FROM fact_pembiayaan_aktif f
            LEFT JOIN dim_kolektibilitas c ON f.collectibility_id=c.collectibility_id{mat_joins}
            WHERE f.dataset_version_id=%s{scope_sql}""",
        agg_params,
    )
    counts = cursor.fetchone() or {}
    context.update(
        collectibility=collectibility,
        nominal=[
            {'id': key, 'label': NOMINAL_LABELS[key]}
            for key in _NOMINAL_ORDER
            if int(counts.get('nom_' + key) or 0) > 0
        ],
        conditions=[
            key for key in _CONDITION_ORDER
            if int(counts.get('cond_' + key) or 0) > 0
        ],
        maturity_status=[
            {'id': code, 'label': STATUS_FILTERS[code][0]}
            for code in STATUS_FILTERS
            if has_position and int(counts.get('mat_' + code) or 0) > 0
        ],
    )
    return context, valid_collectibilities


def _segment_profile(rows, assignments):
    groups = {key: dict(contracts=0, overdue_principal=Decimal('0.00')) for key in SEGMENT_KEYS}
    total = Decimal('0.00')
    for row in rows:
        overdue = row['overdue_principal']
        total += overdue
        group = groups.get(assignments.get(row['active_fact_id']))
        if group is not None:
            group['contracts'] += 1
            group['overdue_principal'] += overdue
    return dict(contracts=len(rows), overdue_principal=total, groups=groups)


def get_monitoring(*, marketing_id=None, sector_id=None, scope='review', collectibility=None,
                   condition='all', search='', sort='arrears_desc', page=1, page_size=10,
                   detail_code=None, expected_publication_id=None, maturity_group=None, maturity_status=None,
                   nominal_group=None, priority_segment=None, concentration_dimension=None, concentration_group=None,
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
    if priority_segment is not None and (not isinstance(priority_segment, str) or priority_segment not in SEGMENT_KEYS):
        raise ValueError('Segmen prioritas tidak dikenali.')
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
    if priority_segment is not None:filters['priority_segment']=priority_segment
    if concentration_clause is not None:
        filters.update(concentration_dimension=concentration_dimension,concentration_group=concentration_group)
    result = dict(publication=None,filters=filters,status='no_publication',
                  context={'marketing':[],'sectors':[],'collectibility':[],'nominal':[],'conditions':[],'maturity_status':[]},
                  summary=dict(contracts=0,contracts_with_arrears=0,npf_contracts=0,
                               outstanding_principal=Decimal('0.00'),overdue_principal=Decimal('0.00')),
                  rows=[],page=1,pages=1,page_size=page_size,detail=None,detail_status=None,segmentation=None)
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
            result['context'], valid_collectibilities = _monitoring_context(cursor, publication, scope)
            if collectibility not in {None, 'NPF', *valid_collectibilities}:
                raise ValueError('Kolektibilitas tidak dikenali.')
            cursor.execute(
                'SELECT f.active_fact_id, f.outstanding_principal, f.overdue_principal, '
                + CATEGORY + ' AS collectibility_code '
                'FROM fact_pembiayaan_aktif f LEFT JOIN dim_kolektibilitas c ON f.collectibility_id=c.collectibility_id '
                'WHERE f.dataset_version_id=%s AND ' + REVIEW_PREDICATE + ' ORDER BY f.active_fact_id ASC',
                (dataset,),
            )
            segmentation = segment_review_contracts(cursor.fetchall(), dataset_version_id=dataset)
            result['segmentation'] = segmentation
            segment_assignments = segmentation['assignments']
            where=['f.dataset_version_id=%s'];params=[dataset]
            if concentration_clause is not None:
                where.append('('+concentration_clause+')');params.extend(concentration_values)
                # Decode the label with the exact same grouping rules; no Excel/query rerun.
                from src.services.concentration_groups import DIMENSIONS,group_identity,NOMINAL_LABELS
                if concentration_dimension=='sector':
                    entry=next((x for x in result['context']['sectors'] if str(x['id'])==concentration_group),None)
                    if entry is None and concentration_group.isdecimal():
                        cursor.execute(
                            'SELECT sector_name AS label FROM dim_sektor WHERE sector_id=%s AND reference_dataset_version_id=%s',
                            (int(concentration_group), reference),
                        )
                        entry = cursor.fetchone()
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
            if scope == 'review' and segmentation['status'] == 'available':
                cursor.execute('SELECT f.active_fact_id,COALESCE(f.overdue_principal,0) AS overdue_principal,'
                               'm.reference_dataset_version_id AS marketing_version,'
                               's.reference_dataset_version_id AS sector_version '+JOINS
                               +' WHERE '+' AND '.join(where), tuple(params))
                matching_rows = cursor.fetchall()
                if any(row['marketing_version'] != reference or row['sector_version'] != reference
                       for row in matching_rows):
                    raise KPIDataError('Kamus tidak sesuai publikasi.')
                result['segment_profile'] = _segment_profile(matching_rows, segment_assignments)
            if priority_segment is not None:
                seg_ids = sorted(fid for fid, key in segment_assignments.items() if key == priority_segment)
                if seg_ids:
                    where.append('f.active_fact_id IN (' + ','.join(['%s'] * len(seg_ids)) + ')')
                    params.extend(seg_ids)
                else:
                    where.append('1=0')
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
            result['rows']=[_row(row,publication,segment_assignments) for row in cursor.fetchall()]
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
                    result['detail']=_row(row,publication,segment_assignments) if row else None
                    result['detail_status']='available' if row else 'not_found'
            return result
    finally:
        try:conn.rollback()
        finally:conn.close()
