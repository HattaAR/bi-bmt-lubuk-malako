"""Marketing workload/context, never an employee rating or model score."""
from collections import defaultdict,Counter
from decimal import Decimal
from src.services.concentration_groups import _aggregate,_ratio,numeric
from src.services.review_criteria import review_flags

COLLECTIBILITY_ORDER = ("L", "KL", "D", "M", "UNKNOWN")
UNKNOWN_MARKETING = "Marketing tidak diketahui"

def _summary(rows):
    result=_aggregate(rows)
    overdue=[numeric(r.get('overdue_principal')) for r in rows]
    by_category = {code: [] for code in COLLECTIBILITY_ORDER}
    flags = []
    for row, value in zip(rows, overdue):
        code = row.get("collectibility_code")
        by_category[code if code in by_category else "UNKNOWN"].append(row)
        flags.append(review_flags(value, code))
    unknown = sum(value is None and not category for value, (_, category) in zip(overdue, flags))
    known = sum(positive or category for positive, category in flags)
    arrears_count = sum(positive for positive, _ in flags)
    review_count = None if unknown else known
    composition = {}
    for code, items in by_category.items():
        category = _aggregate(items)
        count, outstanding = category["contracts"], category["outstanding_principal"]
        composition[code] = {
            "contracts": count,
            "contract_share_percent": _ratio(Decimal(count), result["contracts"]),
            "outstanding_principal": outstanding,
            "outstanding_share_percent": _ratio(outstanding, result["outstanding_principal"]),
        }
    result.update(contracts_with_arrears=None if result['invalid_arrears_records'] else arrears_count,
        known_arrears_contracts=arrears_count,npf_contracts=sum(category for _, category in flags),known_review_contracts=known,
        unknown_review_records=unknown,review_contracts=review_count,
        review_share_percent=_ratio(Decimal(review_count) if review_count is not None else None, result["contracts"]),
        composition={code: category["contracts"] for code, category in composition.items()},
        collectibility=composition,
        arrears_ratio_percent=_ratio(result['overdue_principal'],result['outstanding_principal']))
    result['ratio_reason']=('invalid_nominal' if result['invalid_arrears_records'] or result['invalid_outstanding_records']
        else 'zero_outstanding' if result['outstanding_principal']==0 else None)
    return result

def summarize(rows):
    rows=list(rows)
    identities=[r['active_fact_id'] for r in rows]
    if len(set(identities))!=len(identities):raise ValueError('Identitas fakta berulang pada satu snapshot.')
    groups=defaultdict(list)
    for row in rows:groups[row.get('marketing_id')].append(row)
    result=[]
    for identifier,items in groups.items():
        row=items[0]
        status=row.get('mapping_status') or 'unmapped'
        name = (row.get("marketing_name") or "").strip() if status == "mapped" else ""
        result.append(dict(id=identifier,key='unknown' if identifier is None else str(identifier),
            label=name or UNKNOWN_MARKETING,source_code=row.get('marketing_code'),mapping_status=status,**_summary(items)))
    counts=Counter(g['label'] for g in result)
    for g in result:
        if counts[g['label']]>1:g['label']+=' · #'+g['key']
    result.sort(key=lambda g:(g["label"].startswith(UNKNOWN_MARKETING), g["label"].casefold(), g["key"]))
    return dict(totals=_summary(rows),groups=result)
