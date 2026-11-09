"""Explicit test database provisioning. Copies schema/lookup only, never portfolio data."""

import argparse
import os
import re

from src.database.connection import get_connection
from src.database.check_connection import EXPECTED_TABLES


def test_database_name(name=None):
    name = name if name is not None else os.getenv("BI_BMT_TEST_DB", "")
    if not re.fullmatch(r"bi_bmt_test_[a-z0-9_]{1,45}", name):
        raise ValueError("BI_BMT_TEST_DB wajib bernama bi_bmt_test_*; bi_bmt tidak boleh menjadi database tes.")
    return name


def get_test_connection(*, database=None):
    name = test_database_name(database)
    connection = get_connection(database=name)
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS db")
        if cursor.fetchone()["db"] != name:
            connection.close()
            raise ValueError("Database tes tidak sesuai.")
    return connection


def create_test_database(name):
    """Create a NEW isolated DB; refuses to alter any existing DB or table."""
    name = test_database_name(name)
    definitions = {}
    with get_connection() as source:
        with source.cursor() as cursor:
            cursor.execute("""SELECT TABLE_NAME AS child, REFERENCED_TABLE_NAME AS parent
                FROM information_schema.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL""")
            dependencies = {table: set() for table in EXPECTED_TABLES}
            for row in cursor.fetchall():
                if row["child"] in dependencies and row["child"] != row["parent"]:
                    dependencies[row["child"]].add(row["parent"])
            for table in sorted(EXPECTED_TABLES):
                cursor.execute("SHOW CREATE TABLE " + table)
                definitions[table] = re.sub(r" AUTO_INCREMENT=\d+", "", cursor.fetchone()["Create Table"])
            cursor.execute("""SELECT collectibility_code,collectibility_name,display_order,is_npf_category
                FROM dim_kolektibilitas ORDER BY display_order""")
            lookup = cursor.fetchall()
    with get_connection(database="information_schema") as provision:
        with provision.cursor() as cursor:
            # Name is strictly validated above; no IF NOT EXISTS and no cleanup.
            cursor.execute("CREATE DATABASE " + name + " CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    with get_connection(database=name) as target:
        with target.cursor() as cursor:
            remaining = dict(dependencies)
            while remaining:
                ready = sorted(table for table, parents in remaining.items() if not parents.intersection(remaining))
                if not ready:
                    raise ValueError("Dependensi skema tidak dapat diurutkan.")
                for table in ready:
                    cursor.execute(definitions[table])
                    del remaining[table]
            for row in lookup:
                cursor.execute("""INSERT INTO dim_kolektibilitas
                    (collectibility_code,collectibility_name,display_order,is_npf_category)
                    VALUES (%s,%s,%s,%s)""", tuple(row.values()))
        target.commit()
    return name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Buat database tes BARU dari skema existing; tanpa data portofolio.")
    parser.add_argument("--create", required=True)
    args = parser.parse_args()
    try:
        print("Database tes dibuat:", create_test_database(args.create))
    except Exception:
        # MySQL messages may include host/user details. Never dump credentials.
        print("Pembuatan database tes gagal; periksa nama baru, izin CREATE, dan skema sumber.")
        raise SystemExit(1)
