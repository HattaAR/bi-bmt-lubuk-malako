"""Publication integration tests. Fixtures commit ONLY in bi_bmt_test_* databases."""

from concurrent.futures import ThreadPoolExecutor
import os
from threading import Barrier
import unittest
from unittest.mock import patch
import uuid
from unittest.mock import MagicMock

from test_active_candidate import CandidateFixture, active_row
from tests.mysql_support import get_test_connection, test_database_name
from src.database.active_candidates import load_candidate, assert_dataset_mutable
from src.database.publications import PublicationError, preview_active_candidate, publish_active_candidate
from src.database.active_portfolio import read_active_portfolio


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Opt in using a dedicated BI_BMT_TEST_DB")
class PublicationTests(CandidateFixture):
    def setUp(self):
        super().setUp()
        self.reference.write_bytes(uuid.uuid4().bytes)
        self.prepared = {}
        self.factory = get_test_connection
        self.preparer = patch("src.database.publication_checks.prepare_candidate", side_effect=self.resolve_prepared)
        self.preparer.start()
        self.addCleanup(self.preparer.stop)
        self.admin = self.user("admin")

    def resolve_prepared(self, active_path, reference_path, **kwargs):
        result = self.prepared[str(active_path)]
        self.assertEqual(str(result.reference_source.path), str(reference_path))
        self.assertEqual(result.mapping_version, kwargs["mapping_version"])
        self.assertEqual(result.active_source.sheet, kwargs["active_sheet"])
        result.verify_sources()
        return result

    def user(self, role=None, active=True):
        # Synthetic users without usable login credentials, exclusively in test DB.
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""INSERT INTO app_users(username,display_name,is_active)
                    VALUES(%s,%s,%s)""", ("fixture_" + uuid.uuid4().hex, "Synthetic test user", active))
                user_id = cursor.lastrowid
                if role:
                    cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)", (user_id, role))
            connection.commit()
        return user_id

    def candidate(self, *, anomaly=False):
        # Multiple distinct files survive together throughout each test.
        token = uuid.uuid4().hex
        self.active = self.active.parent / (token + ".xls")
        self.active.write_bytes(token.encode())
        if not self.reference.exists():
            self.reference.write_bytes(uuid.uuid4().bytes)
        row = active_row(tgl_jatuh_tempo="25-Jun-85" if anomaly else "25-Jun-26")
        candidate = self.prepare([(130 if anomaly else 2, row)])
        self.prepared[str(candidate.active_source.path)] = candidate
        stored = load_candidate(candidate, connection_factory=self.factory)
        return stored

    def preview(self, stored, actor=None):
        return preview_active_candidate(stored.dataset_version_id, published_by=actor,
                                        connection_factory=self.factory)

    def publish(self, stored, actor=None):
        return publish_active_candidate(stored.dataset_version_id,
            self.admin if actor is None else actor, connection_factory=self.factory)

    def state(self):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM current_publications ORDER BY dataset_kind")
                pointers = cursor.fetchall()
                cursor.execute("SELECT * FROM dataset_publications ORDER BY publication_id")
                history = cursor.fetchall()
                cursor.execute("SELECT dataset_version_id,status FROM dataset_versions ORDER BY dataset_version_id")
                versions = cursor.fetchall()
        return pointers, history, versions

    def test_preview_is_read_only_and_keeps_unknown_position_and_warning(self):
        stored = self.candidate(anomaly=True)
        before = self.state()
        preview = self.preview(stored, self.admin)
        self.assertTrue(preview["can_publish"])
        self.assertEqual(preview["candidate"]["dataset_version_id"], stored.dataset_version_id)
        self.assertEqual(preview["reference"]["dataset_version_id"], stored.reference_dataset_version_id)
        self.assertEqual(preview["reconciliation"]["rows"], 1)
        self.assertFalse(preview["capabilities"]["position_based_features"])
        self.assertTrue(any(w["rule_code"] == "MATURITY_BEFORE_REALIZATION" for w in preview["warnings"]))
        self.assertEqual(before, self.state())

    def test_publish_repeat_and_old_retry_do_not_reactivate_old_version(self):
        first = self.candidate()
        one = self.publish(first)
        repeated = self.publish(first)
        self.assertEqual(one["publication_id"], repeated["publication_id"])
        self.assertTrue(repeated["reused"])
        second = self.candidate()
        two = self.publish(second)
        self.assertEqual(two["previous_publication_id"], one["publication_id"])
        before = self.state()
        retry = self.publish(first)
        self.assertFalse(retry["is_current"])
        self.assertEqual(before, self.state())
        portfolio = read_active_portfolio(connection_factory=self.factory)
        self.assertEqual(portfolio["publication"]["publication_id"], two["publication_id"])
        self.assertEqual(len(portfolio["rows"]), 1)
        # A newer ready candidate must not affect the active reader.
        self.candidate()
        self.assertEqual(read_active_portfolio(connection_factory=self.factory)["publication"], portfolio["publication"])

    def test_admin_must_exist_be_active_and_have_admin_role(self):
        stored = self.candidate()
        for actor in (0, self.user("executive"), self.user("admin", active=False), self.user()):
            with self.subTest(actor=actor):
                before = self.state()
                with self.assertRaises(PublicationError):
                    self.publish(stored, actor)
                self.assertEqual(before, self.state())

    def test_not_ready_or_blocking_finding_prevents_publish(self):
        for reason in ("not_ready", "blocking"):
            with self.subTest(reason=reason):
                stored = self.candidate()
                with self.factory() as connection:
                    with connection.cursor() as cursor:
                        if reason == "not_ready":
                            cursor.execute("UPDATE dataset_versions SET status='invalid' WHERE dataset_version_id=%s", (stored.dataset_version_id,))
                        else:
                            cursor.execute("""INSERT INTO validation_findings(dataset_version_id,rule_code,severity,message)
                                VALUES(%s,%s,%s,%s)""", (stored.reference_dataset_version_id,"TEST_BLOCK","blocking","synthetic blocker"))
                    connection.commit()
                before = self.state()
                with self.assertRaises(PublicationError):
                    self.publish(stored)
                self.assertEqual(before, self.state())
                # New dictionary identity isolates the blocking case from other tests.
                self.reference = self.reference.parent / (uuid.uuid4().hex + ".xls")

    def test_tampered_fact_or_missing_reconciliation_prevents_publish(self):
        for reason in ("money", "reconciliation"):
            stored = self.candidate()
            with self.factory() as connection:
                with connection.cursor() as cursor:
                    if reason == "money":
                        cursor.execute("UPDATE fact_pembiayaan_aktif SET original_principal=0 WHERE dataset_version_id=%s", (stored.dataset_version_id,))
                    else:
                        cursor.execute("UPDATE validation_findings SET rule_code='TEST_REMOVED_CONTROL' WHERE dataset_version_id=%s AND rule_code='RECONCILIATION_PASSED'", (stored.dataset_version_id,))
                connection.commit()
            before = self.state()
            with self.assertRaises(PublicationError):
                self.publish(stored)
            self.assertEqual(before, self.state())

    def test_failure_after_history_insert_restores_old_pointer_and_ready_status(self):
        previous = self.publish(self.candidate())
        next_candidate = self.candidate()
        before = self.state()
        with patch("src.database.publications._set_current", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                self.publish(next_candidate)
        self.assertEqual(before, self.state())
        self.assertEqual(read_active_portfolio(connection_factory=self.factory)["publication"]["publication_id"], previous["publication_id"])

    def test_failure_after_pointer_update_also_rolls_back_history_and_status(self):
        from src.database.publications import _set_current
        self.publish(self.candidate())
        stored = self.candidate()
        before = self.state()

        def fail_after_update(*args):
            _set_current(*args)
            raise RuntimeError("injected after pointer update")

        with patch("src.database.publications._set_current", side_effect=fail_after_update):
            with self.assertRaises(RuntimeError):
                self.publish(stored)
        self.assertEqual(before, self.state())

    def test_missing_warning_or_changed_source_blocks_publication(self):
        stored = self.candidate(anomaly=True)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""UPDATE validation_findings SET severity='information'
                    WHERE dataset_version_id=%s AND rule_code='POSITION_DATE_UNKNOWN'""", (stored.dataset_version_id,))
            connection.commit()
        before = self.state()
        with self.assertRaises(PublicationError):
            self.publish(stored)
        self.assertEqual(before, self.state())
        source_changed = self.candidate()
        self.active.write_bytes(b"changed-after-validation")
        with self.assertRaises(PublicationError):
            self.publish(source_changed)

    def test_publication_honors_the_same_advisory_lock_as_etl(self):
        from src.database.active_candidates import lock_name, CandidateLoadError
        stored = self.candidate()
        with self.factory() as connection:
            with connection.cursor() as cursor:
                name = lock_name(cursor)
                cursor.execute("SELECT GET_LOCK(%s,0) AS acquired", (name,))
                self.assertEqual(cursor.fetchone()["acquired"], 1)
                try:
                    with self.assertRaises(CandidateLoadError):
                        publish_active_candidate(stored.dataset_version_id, self.admin,
                                                 connection_factory=self.factory, lock_timeout=0)
                finally:
                    cursor.execute("SELECT RELEASE_LOCK(%s)", (name,))

    def test_published_active_and_referenced_dictionary_are_guarded(self):
        stored = self.candidate()
        self.publish(stored)
        with self.factory() as connection:
            with connection.cursor() as cursor:
                for version_id in (stored.dataset_version_id, stored.reference_dataset_version_id):
                    with self.assertRaises(ValueError):
                        assert_dataset_mutable(cursor, version_id)
        # ETL rerun remains a read-only reuse, even after publication.
        candidate = next(iter(self.prepared.values()))
        self.assertTrue(load_candidate(candidate, connection_factory=self.factory).reused)

    def test_concurrent_publish_of_same_candidate_creates_one_publication(self):
        stored = self.candidate()
        barrier = Barrier(2)

        def worker():
            barrier.wait(timeout=10)
            return self.publish(stored)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: worker(), range(2)))
        self.assertEqual(outcomes[0]["publication_id"], outcomes[1]["publication_id"])
        self.assertEqual(sorted(o["reused"] for o in outcomes), [False, True])

    def test_concurrent_different_candidates_form_a_single_history_chain(self):
        first, second = self.candidate(), self.candidate()
        barrier = Barrier(2)

        def worker(stored):
            barrier.wait(timeout=10)
            return self.publish(stored)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(worker, (first, second)))
        by_id = {outcome["publication_id"]: outcome for outcome in outcomes}
        current = read_active_portfolio(connection_factory=self.factory)["publication"]
        self.assertIn(current["publication_id"], by_id)
        self.assertIn(current["previous_publication_id"], by_id)

    def test_reader_rejects_partial_result_if_privileged_sql_changes_a_reference(self):
        stored = self.candidate()
        self.publish(stored)
        self.reference = self.reference.parent / (uuid.uuid4().hex + ".xls")
        other = self.candidate()
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""UPDATE fact_pembiayaan_aktif SET marketing_id=(
                    SELECT marketing_id FROM dim_marketing
                    WHERE reference_dataset_version_id=%s AND marketing_code=%s)
                    WHERE dataset_version_id=%s""", (other.reference_dataset_version_id,"001",stored.dataset_version_id))
            connection.commit()
        with self.assertRaises(PublicationError):
            read_active_portfolio(connection_factory=self.factory)


class TestDatabaseGuardTests(unittest.TestCase):
    def test_production_and_unrelated_database_names_are_rejected(self):
        for name in ("bi_bmt", "BI_BMT", "mysql", "bi_bmt_test_", "bi_bmt_test_x;DROP DATABASE bi_bmt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                test_database_name(name)

    def test_reader_without_publication_does_not_query_ready_candidates(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = None
        portfolio = read_active_portfolio(connection_factory=lambda: connection)
        self.assertEqual(portfolio["rows"], [])
        self.assertIsNone(portfolio["publication"])
        sql = " ".join(call.args[0] for call in cursor.execute.call_args_list)
        self.assertNotIn("fact_pembiayaan_aktif", sql)
        self.assertNotIn("MAX(", sql.upper())


if __name__ == "__main__":
    unittest.main()
