"""Read reviewed fixture transactions inside the detail's active snapshot."""
import os
import re

from src.services.maturity import confirmed_position


def recent_deposits(cursor, publication, account_id, realization):
    """None means history unavailable. An empty list requires verified coverage."""
    target = os.environ.get("BI_BMT_DEPOSIT_TEST_DATABASE", "")
    if not re.fullmatch(r"bi_bmt_test_[a-z0-9_]{1,45}", target):
        return None
    if not confirmed_position(publication) or not realization:
        return None
    position = publication["position_date"]
    if realization > position:
        return None
    cursor.execute("SELECT DATABASE() AS db")
    if cursor.fetchone()["db"] != target:
        return None
    scope = (publication["publication_id"], account_id)
    cursor.execute("""SELECT 1 FROM test_deposit_coverage
        WHERE publication_id=%s AND account_id=%s AND reviewed=1
          AND covered_from<=%s AND covered_through>=%s""", (*scope, realization, position))
    if not cursor.fetchone():
        return None
    cursor.execute("""SELECT posted_on, principal FROM test_deposit_event
        WHERE publication_id=%s AND account_id=%s AND posted_on BETWEEN %s AND %s
          AND internal_code=300 AND principal>0 AND (reversed_on IS NULL OR reversed_on>%s)
        ORDER BY posted_on DESC, event_id DESC LIMIT 3""", (*scope, realization, position, position))
    return list(cursor.fetchall())
