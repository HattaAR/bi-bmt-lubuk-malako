"""Shared conditions for Perlu Ditinjau in published financing."""

REVIEW_CATEGORIES = ("KL", "D", "M")
REVIEW_PREDICATE = (
    "(f.overdue_principal>0 OR c.collectibility_code IN ("
    + ",".join(f"'{code}'" for code in REVIEW_CATEGORIES)
    + "))"
)


def review_flags(overdue, category):
    """Return whether arrears are positive and whether the source category qualifies."""
    return overdue is not None and overdue > 0, category in REVIEW_CATEGORIES
