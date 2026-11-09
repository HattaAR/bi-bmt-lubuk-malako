"""Opt-in tests against existing MySQL tables. All test writes are rolled back."""

import os
import unittest
from unittest.mock import patch
import uuid

from test_active_candidate import CandidateFixture, active_row
from tests.mysql_support import get_test_connection
from src.database.active_candidates import (
    CandidateLoadError, load_candidate, reconcile_candidate, store_candidate,
)


TABLES = (
    "source_files", "dataset_versions", "dataset_sources", "dim_marketing",
    "dim_sektor", "dim_rekening", "dim_tanggal", "fact_pembiayaan_aktif",
    "validation_findings", "dataset_publications", "current_publications",
)


def counts(connection):
    with connection.cursor() as cursor:
        result = {}
        for table in TABLES:
            cursor.execute("SELECT COUNT(*) AS n FROM " + table)
            result[table] = cursor.fetchone()["n"]
        return result


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Set BI_BMT_MYSQL_TESTS=1 for local MySQL tests")
class MySQLCandidateTests(CandidateFixture):
    def setUp(self):
        super().setUp()
        # Unique synthetic source identity; never reuse a real committed candidate.
        self.active.write_bytes(uuid.uuid4().bytes)
        self.reference.write_bytes(uuid.uuid4().bytes)
        self.connection = get_test_connection()
        self.addCleanup(self.connection.close)
        self.addCleanup(self.connection.rollback)
        self.before = counts(self.connection)
        self.connection.rollback()

    def test_store_repeat_and_published_candidate_are_immutable(self):
        candidate = self.prepare([(130, active_row(tgl_jatuh_tempo="25-Jun-85"))])
        with self.connection.cursor() as cursor:
            result = store_candidate(cursor, candidate)
            self.assertEqual(result.status, "ready")
            self.assertFalse(result.reused)
            after_first = counts(self.connection)
            repeated = store_candidate(cursor, candidate)
            self.assertEqual(result.dataset_version_id, repeated.dataset_version_id)
            self.assertTrue(repeated.reused)
            self.assertEqual(after_first, counts(self.connection))
            cursor.execute("""SELECT a.account_number, f.maturity_date_key,
                f.contract_duration_days, f.model_input_status, f.recorded_marketing_code
                FROM fact_pembiayaan_aktif f JOIN dim_rekening a USING (account_id)
                WHERE f.dataset_version_id=%s""", (result.dataset_version_id,))
            row = cursor.fetchone()
            # Avoid unittest assertion output leaking account values if broken.
            self.assertTrue(row["account_number"] == "0000123")
            self.assertTrue(row["recorded_marketing_code"] == "001")
            self.assertIsNone(row["maturity_date_key"])
            self.assertIsNone(row["contract_duration_days"])
            self.assertEqual(row["model_input_status"], "ineligible")
            cursor.execute("UPDATE dataset_versions SET status='published' WHERE dataset_version_id=%s",
                           (result.dataset_version_id,))
            repeated = store_candidate(cursor, candidate)
            self.assertEqual(repeated.status, "published")
            self.assertEqual(after_first, counts(self.connection))
        self.connection.rollback()
        self.assertEqual(self.before, counts(self.connection))

    def test_changed_mapping_gets_a_separate_candidate(self):
        candidate = self.prepare()
        second_candidate = self.prepare(mapping_version="active-test-v2")
        with self.connection.cursor() as cursor:
            first = store_candidate(cursor, candidate)
            second = store_candidate(cursor, second_candidate)
            self.assertNotEqual(first.dataset_version_id, second.dataset_version_id)
            self.assertNotEqual(first.reference_dataset_version_id, second.reference_dataset_version_id)
            self.assertEqual(first.reconciliation, second.reconciliation)

    def test_unmapped_dimensions_and_unknown_keep_money_and_source_code(self):
        candidate = self.prepare([(2, active_row(kode_group1="099", kolektibilitas="X"))])
        with self.connection.cursor() as cursor:
            result = store_candidate(cursor, candidate)
            self.assertEqual(result.reconciliation["unmapped_marketing"], 1)
            self.assertEqual(result.reconciliation["collectibility"], {"UNKNOWN": 1})
            cursor.execute("SELECT recorded_marketing_code FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s",
                           (result.dataset_version_id,))
            self.assertEqual(cursor.fetchone()["recorded_marketing_code"], "099")

    def test_sql_reconciliation_rejects_corrupted_total_or_category(self):
        candidate = self.prepare()
        with self.connection.cursor() as cursor:
            result = store_candidate(cursor, candidate)
            cursor.execute("UPDATE fact_pembiayaan_aktif SET original_principal=original_principal+0.01 WHERE dataset_version_id=%s",
                           (result.dataset_version_id,))
            with self.assertRaises(CandidateLoadError):
                reconcile_candidate(cursor, candidate, result.dataset_version_id,
                                    result.reference_dataset_version_id)

    def test_reconciliation_rejects_a_fact_assigned_to_the_wrong_marketing(self):
        from test_active_candidate import reference_row
        candidate = self.prepare(references=[(2, reference_row()),
            (3, reference_row(kode_group1="002", deskripsi_group1="Petugas B"))])
        with self.connection.cursor() as cursor:
            result = store_candidate(cursor, candidate)
            cursor.execute("""UPDATE fact_pembiayaan_aktif SET marketing_id=(
                SELECT marketing_id FROM dim_marketing
                WHERE reference_dataset_version_id=%s AND marketing_code=%s)
                WHERE dataset_version_id=%s""", (result.reference_dataset_version_id,
                                                  "002", result.dataset_version_id))
            with self.assertRaises(CandidateLoadError):
                reconcile_candidate(cursor, candidate, result.dataset_version_id,
                                    result.reference_dataset_version_id)

    def test_wrapper_rolls_back_all_rows_when_reconciliation_fails(self):
        candidate = self.prepare()
        with patch("src.database.active_candidates.reconcile_candidate",
                   side_effect=CandidateLoadError("injected reconciliation failure")):
            with self.assertRaises(CandidateLoadError):
                load_candidate(candidate, connection_factory=get_test_connection)
        self.connection.rollback()
        self.assertEqual(self.before, counts(self.connection))

    def test_actual_unique_constraint_failure_rolls_back_partial_fact_load(self):
        import pymysql
        candidate = self.prepare([(2, active_row()), (3, active_row("0000456"))])
        # Inject corruption after validation to exercise a real INSERT failure
        # after at least one fact was inserted, not a mocked SQL exception.
        candidate.rows[1].account_number = candidate.rows[0].account_number
        with self.assertRaises(pymysql.IntegrityError) as caught:
            load_candidate(candidate, connection_factory=get_test_connection)
        self.assertEqual(caught.exception.args[0], 1062)
        self.connection.rollback()
        self.assertEqual(self.before, counts(self.connection))

    def test_wrapper_rolls_back_when_source_changes_after_inserts(self):
        candidate = self.prepare()
        real_reconcile = reconcile_candidate

        def change_source(*args):
            result = real_reconcile(*args)
            self.active.write_bytes(b"changed-after-inserts")
            return result

        with patch("src.database.active_candidates.reconcile_candidate", side_effect=change_source):
            with self.assertRaises(ValueError):
                load_candidate(candidate, connection_factory=get_test_connection)
        self.connection.rollback()
        self.assertEqual(self.before, counts(self.connection))

    def test_advisory_lock_blocks_other_loader(self):
        from src.database.active_candidates import lock_name
        with self.connection.cursor() as cursor:
            name = lock_name(cursor)
            cursor.execute("SELECT GET_LOCK(%s,0) AS acquired", (name,))
            self.assertEqual(cursor.fetchone()["acquired"], 1)
            try:
                with self.assertRaises(CandidateLoadError):
                    load_candidate(self.prepare(), connection_factory=get_test_connection, lock_timeout=0)
            finally:
                cursor.execute("SELECT RELEASE_LOCK(%s)", (name,))


if __name__ == "__main__":
    unittest.main()
