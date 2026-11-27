"""Approved two-position comparison for the isolated dashboard demonstration."""

from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re

TEST_KPI_DEFINITION = "active-kpis-v1"
VERSION_FIELDS = ("schema_version", "mapping_version", "validation_rule_version")
METRICS = ("active_contracts", "outstanding_principal", "overdue_principal")
COMPOSITION_METRICS = ("contracts", "outstanding_principal")


def confirmed(report):
    return type(report["position_date"]) is date and report["position_date_status"] == "confirmed"


def publication_signature(report):
    """Bind approval to the exact position, coverage, versions and source identity."""
    fields = {key: report[key] for key in (
        "publication_id", "dataset_version_id", "reference_dataset_version_id",
        "position_date", "position_date_status", "scope_description", *VERSION_FIELDS,
    )}
    fields["sources"] = sorted(zip(report["source_hashes"], (s["sheet"] for s in report["sources"])))
    return sha256(json.dumps(fields, sort_keys=True, default=str).encode()).hexdigest()


def published_positions(reports, current):
    """The current publication's ancestry defines which version represents a date."""
    if not current:
        return {}
    by_id = {row["publication_id"]: row for row in reports}
    next_id = current["publication_id"]
    positions, seen = {}, set()
    while next_id is not None:
        row = by_id.get(next_id)
        if row is None or next_id in seen or row["status"] != "published":
            return {}
        seen.add(next_id)
        if confirmed(row):
            positions.setdefault(row["position_date"], row)
        next_id = row["previous_publication_id"]
    return positions


def pair_has_independent_sources(early, late):
    a, b = set(early["source_hashes"]), set(late["source_hashes"])
    return bool(a and b and all(a | b) and a.isdisjoint(b))


def matching_definitions(early, late):
    return all(early[key] and early[key] == late[key] for key in VERSION_FIELDS)


def approved_pairs(reports, current, evidence):
    by_signature = {publication_signature(row): row for row in published_positions(reports, current).values()
                    if row["source_hashes"]}
    approved = {}
    for item in evidence:
        required_text = ("early_signature", "late_signature", "scope_evidence", "definition_evidence")
        if (not isinstance(item, dict) or item.get("kpi_definition") != TEST_KPI_DEFINITION
                or not all(isinstance(item.get(key), str) and item[key].strip() for key in required_text)):
            continue
        early = by_signature.get(item["early_signature"])
        late = by_signature.get(item["late_signature"])
        if (early and late and early["position_date"] < late["position_date"]
                and pair_has_independent_sources(early, late) and matching_definitions(early, late)):
            approved[early["publication_id"], late["publication_id"]] = (early, late)
    return approved


def test_evidence(cursor):
    """Only the actual isolated schema may consume an operator-owned test manifest."""
    filename = os.getenv("BI_BMT_TREND_TEST_APPROVALS")
    if not filename:
        return []
    cursor.execute("SELECT DATABASE() AS database_name")
    database = cursor.fetchone()["database_name"]
    if not isinstance(database, str) or not re.fullmatch(r"bi_bmt_test_[a-z0-9_]{1,45}", database):
        return []
    try:
        with Path(filename).open("rb") as manifest:
            content = manifest.read(65537)
        if len(content) > 65536:
            return []
        evidence = json.loads(content)
    except (OSError, ValueError):
        return []
    if not isinstance(evidence, dict) or evidence.get("database") != database:
        return []
    pairs = evidence.get("pairs")
    return pairs if isinstance(pairs, list) else []


def compare_snapshots(start, end):
    """Subtract published KPI values in the same units, including NPF percentage points."""
    def change(before, after):
        return before, after, after - before

    a, b = start["kpis"], end["kpis"]
    metrics = {key: change(a[key], b[key]) for key in METRICS}
    if a["npf_percent"] is not None and b["npf_percent"] is not None:
        metrics["npf_percent"] = change(a["npf_percent"], b["npf_percent"])
    end_categories = {row["code"]: row for row in end["composition"]}
    composition = {
        row["code"]: {key: change(row[key], end_categories[row["code"]][key]) for key in COMPOSITION_METRICS}
        for row in start["composition"]
    }
    return {"metrics": metrics, "composition": composition}
