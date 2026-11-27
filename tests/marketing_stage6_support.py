"""Synthetic case where monitoring count and proportion tell different stories."""

from contextlib import contextmanager
import os
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from tests.mysql_support import create_test_database, get_test_connection, test_database_name
from tests.test_active_kpis import ActiveKPIMySQLTests
from tests.test_auth_mysql import AuthMySQLTests


@contextmanager
def synthetic_database():
    source = test_database_name(os.environ.get("BI_BMT_TEST_SCHEMA_SOURCE"))
    with patch.dict(os.environ, {"DB_NAME": source}):
        name = create_test_database("bi_bmt_test_mk6_" + uuid4().hex[:12])
    holder = SimpleNamespace(database=name, factory=lambda: get_test_connection(database=name))
    holder.portfolio = lambda facts: ActiveKPIMySQLTests.portfolio(holder, facts)
    users, ids = {}, []
    try:
        for role in ("admin", "executive"):
            user_id, username, password = AuthMySQLTests.user(holder, (role,))
            ids.append(user_id)
            users[role] = (username, password)
        holder.actor = ids[0]
        yield holder, users
    finally:
        if ids:
            with holder.factory() as connection, connection.cursor() as cursor:
                cursor.executemany("UPDATE app_users SET is_active=0, password_hash=NULL WHERE user_id=%s",
                                   [(user_id,) for user_id in ids])
                connection.commit()


def rows():
    return (
        [("L", "10000000", "1000000", "0", 0, 0)] * 28
        + [("L", "10000000", "1000000", "0", 0, 1)] * 4
        + [("L", "10000000", "1500000", "50000", 0, 0)] * 2
        + [("L", "10000000", "1500000", "50000", 0, 1)]
        + [("KL", "10000000", "9000000", "200000", 0, 0)] * 2
        + [
            ("KL", "10000000", "9000000", "200000", 0, 1),
            ("D", "10000000", "5000000", "0", 0, 0),
            ("M", "10000000", "7000000", "0", 0, 1),
        ]
        + [("L", "10000000", "2000000", "0", 1, 0)] * 6
        + [
            ("L", "10000000", "3000000", "100000", 1, 0),
            ("KL", "10000000", "8000000", "300000", 1, 1),
            ("D", "10000000", "4000000", "0", 1, 0),
            ("M", "10000000", "6000000", "0", 1, 1),
            ("L", "10000000", "0", "0", 0, 0),
            ("OTHER", "10000000", "2000000", "100000", 0, 1),
        ]
    )


def install_fixture(holder):
    stored = ActiveKPIMySQLTests.portfolio(holder, rows())
    with holder.factory() as connection, connection.cursor() as cursor:
        for identifier, label in zip(stored["marketing"], ("Marketing A", "Marketing B")):
            cursor.execute("UPDATE dim_marketing SET marketing_name=%s WHERE marketing_id=%s", (label, identifier))
        for identifier, label in zip(stored["sectors"], ("Sektor A", "Sektor B")):
            cursor.execute("UPDATE dim_sektor SET sector_name=%s WHERE sector_id=%s", (label, identifier))
        cursor.execute(
            "INSERT INTO dim_marketing (reference_dataset_version_id, marketing_code, marketing_name, mapping_status)"
            " VALUES (%s, 'UNKNOWN-SYNTHETIC', '', 'unmapped')",
            (stored["reference"],),
        )
        unknown = cursor.lastrowid
        cursor.execute(
            "UPDATE fact_pembiayaan_aktif SET marketing_id=%s WHERE dataset_version_id=%s AND source_row_number IN (52,53)",
            (unknown, stored["dataset"]),
        )
        cursor.execute(
            "UPDATE dataset_versions SET report_name=%s WHERE dataset_version_id=%s",
            ("Portofolio sintetis", stored["dataset"]),
        )
        connection.commit()
    stored["marketing"].append(unknown)
    return stored
