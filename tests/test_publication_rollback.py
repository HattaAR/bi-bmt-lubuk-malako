"""Automated tests for atomic publication reactivation (rollback), guards, UI, and executive stale checks."""

from datetime import date, timedelta
from decimal import Decimal
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

from streamlit.testing.v1 import AppTest

from src.auth.actions import read_historical, read_monitoring, simulate_monitoring_principal
from src.auth.admin_actions import reactivate_admin_publication, read_admin_history_detail
from src.auth.service import read_principal
from src.auth.session import AccessDenied, establish_session
from src.database.active_candidates import load_candidate
from src.database.active_portfolio import read_active_portfolio
from src.database.historical import load_historical, publish_historical
from src.database.historical_analysis import get_historical_summary
from src.database.historical_schema import apply_historical_schema
from src.database.publication_checks import PublicationError
from src.database.publications import (
    parse_reactivation_history,
    publish_active_candidate,
    reactivate_publication,
)
from src.etl.active_candidate import Source
from tests.mysql_support import create_test_database, get_test_connection
from tests.test_active_candidate import CandidateFixture, active_row
from tests.upload_history_fixture import populate

ROOT = Path(__file__).resolve().parents[1]


def _synthetic_historical_candidate(path, *, rows_spec):
    from src.etl.historical import HistoricalCandidate, classify_dates

    path = Path(path)
    path.write_bytes(b"Synthetic historical rollback fixture:" + str(path).encode() + repr(rows_spec).encode())
    base = date(2021, 1, 1)
    rows = []
    for index, (duration, delay, amount) in enumerate(rows_spec):
        maturity = base + timedelta(days=duration)
        completion = maturity + timedelta(days=delay)
        row = classify_dates(base, maturity, completion)
        row.update(source_row_number=index + 2, original_principal=Decimal(amount), raw_values={})
        rows.append(row)
    return HistoricalCandidate(
        Source(path, "SQLRESULT", hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size),
        rows,
    )


class ReactivationNotesUnitTests(unittest.TestCase):
    def test_parse_reactivation_history_handles_empty_and_legacy_notes(self):
        self.assertEqual(parse_reactivation_history(None), [])
        self.assertEqual(parse_reactivation_history(""), [])
        self.assertEqual(parse_reactivation_history("catatan manual lama"), [])
        self.assertEqual(parse_reactivation_history('{"reactivations": [{"to_publication_id": 1}]}'),
                         [{"to_publication_id": 1}])


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated test DB required")
class PublicationRollbackMySQLTests(CandidateFixture):
    @classmethod
    def setUpClass(cls):
        cls.db = "bi_bmt_test_rollback_" + uuid.uuid4().hex[:20]
        create_test_database(cls.db)
        cls.factory = staticmethod(lambda: get_test_connection(database=cls.db))
        with cls.factory() as connection:
            apply_historical_schema(connection)

    @classmethod
    def tearDownClass(cls):
        from src.database.connection import get_connection
        from tests.mysql_support import test_database_name
        name = test_database_name(cls.db)
        with get_connection(database="information_schema") as conn:
            with conn.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS `{name}`")

    def setUp(self):
        super().setUp()
        self.reference.write_bytes(uuid.uuid4().bytes)
        self.prepared = {}
        self.preparer = patch("src.database.publication_checks.prepare_candidate", side_effect=self._resolve_prepared)
        self.preparer.start()
        self.addCleanup(self.preparer.stop)
        self.admin_id = self._create_user("admin")
        self.exec_id = self._create_user("executive")

    def _resolve_prepared(self, active_path, reference_path, **kwargs):
        result = self.prepared[str(active_path)]
        result.verify_sources()
        return result

    def _create_user(self, role=None, active=True):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO app_users(username,display_name,is_active) VALUES(%s,%s,%s)",
                    ("rb_" + uuid.uuid4().hex[:16], f"User {role or 'none'}", active),
                )
                user_id = cursor.lastrowid
                if role:
                    cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)", (user_id, role))
            connection.commit()
        return user_id

    def _publish_active(self, *, outstanding="10000000", overdue="1000000"):
        token = uuid.uuid4().hex
        self.active = self.active.parent / (token + ".xls")
        self.active.write_bytes(token.encode())
        if not self.reference.exists():
            self.reference.write_bytes(uuid.uuid4().bytes)
        row = active_row(
            no_rekening="1001001001",
            jml_pinjaman="30000000",
            saldo_nominatif=outstanding,
            tunggakan_pokok=overdue,
            tgl_jatuh_tempo="25-Jun-26",
        )
        candidate = self.prepare([(2, row)])
        self.prepared[str(candidate.active_source.path)] = candidate
        stored = load_candidate(candidate, connection_factory=self.factory)
        pub = publish_active_candidate(stored.dataset_version_id, self.admin_id, connection_factory=self.factory)
        return stored, pub

    def _publish_historical(self, rows_spec):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        candidate = _synthetic_historical_candidate(Path(temp.name) / (uuid.uuid4().hex + ".xls"), rows_spec=rows_spec)
        stored = load_historical(candidate, admin_id=self.admin_id, connection_factory=self.factory)
        pub = publish_historical(stored["dataset_version_id"], self.admin_id, publish=True, connection_factory=self.factory)
        return stored, pub

    def _snapshot_tables(self):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM current_publications ORDER BY dataset_kind")
                pointers = cursor.fetchall()
                cursor.execute("SELECT * FROM dataset_publications ORDER BY publication_id")
                publications = cursor.fetchall()
        return pointers, publications

    def _session_state(self, user_id):
        state = {}
        with patch("src.auth.service.get_connection", self.factory):
            establish_session(state, read_principal(user_id, connection_factory=self.factory))
        return state

    def test_active_rollback_redirects_pointer_without_duplicate_publication_and_logs_audit(self):
        v1, pub1 = self._publish_active(outstanding="10000000", overdue="1000000")
        v2, pub2 = self._publish_active(outstanding="25000000", overdue="5000000")
        _, before_pubs = self._snapshot_tables()
        before_count = len(before_pubs)

        result = reactivate_publication(
            pub1["publication_id"],
            self.admin_id,
            dataset_kind="active",
            expected_current_publication_id=pub2["publication_id"],
            reason="Koreksi ekspor sementara",
            connection_factory=self.factory,
        )
        self.assertEqual(result["publication_id"], pub1["publication_id"])
        self.assertEqual(result["previous_current_publication_id"], pub2["publication_id"])
        self.assertTrue(result["is_current"])
        self.assertEqual(result["reason"], "Koreksi ekspor sementara")

        _, after_pubs = self._snapshot_tables()
        self.assertEqual(len(after_pubs), before_count)

        portfolio = read_active_portfolio(connection_factory=self.factory)
        self.assertEqual(portfolio["publication"]["publication_id"], pub1["publication_id"])
        self.assertEqual(portfolio["rows"][0]["outstanding_principal"], Decimal("10000000.00"))

        admin_state = self._session_state(self.admin_id)
        with patch("src.auth.service.get_connection", self.factory):
            detail1 = read_admin_history_detail(admin_state, v1.dataset_version_id, connection_factory=self.factory)
            detail2 = read_admin_history_detail(admin_state, v2.dataset_version_id, connection_factory=self.factory)
        self.assertTrue(detail1["publication"]["is_current"])
        self.assertFalse(detail1["publication"]["can_reactivate"])
        self.assertEqual(len(detail1["publication"]["reactivations"]), 1)
        self.assertEqual(detail1["publication"]["reactivations"][0]["reason"], "Koreksi ekspor sementara")
        self.assertEqual(detail1["publication"]["reactivations"][0]["from_publication_id"], pub2["publication_id"])
        self.assertFalse(detail2["publication"]["is_current"])
        self.assertTrue(detail2["publication"]["can_reactivate"])

    def test_historical_rollback_updates_pointer_and_executive_historical_summary(self):
        v1, pub1 = self._publish_historical([(90, 0, 5000000), (90, 10, 12000000)])
        v2, pub2 = self._publish_historical([(90, 0, 5000000), (180, 0, 20000000), (365, 20, 60000000)])
        self.assertEqual(get_historical_summary(connection_factory=self.factory)["contracts"], 3)

        result = reactivate_publication(
            pub1["publication_id"],
            self.admin_id,
            dataset_kind="historical",
            expected_current_publication_id=pub2["publication_id"],
            reason="Kembalikan snapshot historis awal",
            connection_factory=self.factory,
        )
        self.assertEqual(result["dataset_kind"], "historical")
        self.assertEqual(result["publication_id"], pub1["publication_id"])

        exec_state = self._session_state(self.exec_id)
        with patch("src.auth.service.get_connection", self.factory):
            summary = read_historical(exec_state, connection_factory=self.factory)
        self.assertEqual(summary["publication"]["publication_id"], pub1["publication_id"])
        self.assertEqual(summary["contracts"], 2)

        admin_state = self._session_state(self.admin_id)
        with patch("src.auth.service.get_connection", self.factory):
            detail1 = read_admin_history_detail(admin_state, v1["dataset_version_id"], connection_factory=self.factory)
            detail2 = read_admin_history_detail(admin_state, v2["dataset_version_id"], connection_factory=self.factory)
        self.assertFalse(detail1["publication"]["can_reactivate"])
        self.assertTrue(detail2["publication"]["can_reactivate"])
        self.assertEqual(len(detail1["publication"]["reactivations"]), 1)

    def test_guards_reject_non_admin_unconfirmed_already_current_and_stale_expected(self):
        _, pub1 = self._publish_active(outstanding="11000000", overdue="1000000")
        _, pub2 = self._publish_active(outstanding="22000000", overdue="2000000")
        before = self._snapshot_tables()

        inactive_admin = self._create_user("admin", active=False)
        for bad_actor in (0, self.exec_id, inactive_admin, self._create_user(None)):
            with self.subTest(bad_actor=bad_actor), self.assertRaises(PublicationError) as caught:
                reactivate_publication(
                    pub1["publication_id"],
                    bad_actor,
                    expected_current_publication_id=pub2["publication_id"],
                    connection_factory=self.factory,
                )
            self.assertEqual(caught.exception.code, "ADMIN_REQUIRED")
        self.assertEqual(before, self._snapshot_tables())

        exec_state = self._session_state(self.exec_id)
        with patch("src.auth.service.get_connection", self.factory):
            with self.assertRaises(AccessDenied):
                reactivate_admin_publication(
                    exec_state,
                    pub1["publication_id"],
                    dataset_kind="active",
                    expected_current_publication_id=pub2["publication_id"],
                    confirmed=True,
                    connection_factory=self.factory,
                )
        self.assertEqual(before, self._snapshot_tables())

        admin_state = self._session_state(self.admin_id)
        with patch("src.auth.service.get_connection", self.factory):
            with self.assertRaises(ValueError):
                reactivate_admin_publication(
                    admin_state,
                    pub1["publication_id"],
                    dataset_kind="active",
                    expected_current_publication_id=pub2["publication_id"],
                    confirmed=False,
                    connection_factory=self.factory,
                )
        self.assertEqual(before, self._snapshot_tables())

        with self.assertRaises(PublicationError) as already:
            reactivate_publication(
                pub2["publication_id"],
                self.admin_id,
                expected_current_publication_id=pub2["publication_id"],
                connection_factory=self.factory,
            )
        self.assertEqual(already.exception.code, "ALREADY_CURRENT")
        self.assertEqual(before, self._snapshot_tables())

        with self.assertRaises(PublicationError) as stale:
            reactivate_publication(
                pub1["publication_id"],
                self.admin_id,
                expected_current_publication_id=pub1["publication_id"],
                connection_factory=self.factory,
            )
        self.assertEqual(stale.exception.code, "CURRENT_CHANGED")
        self.assertEqual(before, self._snapshot_tables())

        with self.assertRaises(PublicationError) as mismatch:
            reactivate_publication(
                pub1["publication_id"],
                self.admin_id,
                dataset_kind="historical",
                expected_current_publication_id=pub2["publication_id"],
                connection_factory=self.factory,
            )
        self.assertEqual(mismatch.exception.code, "KIND_MISMATCH")
        self.assertEqual(before, self._snapshot_tables())

    def test_atomicity_rolls_back_pointer_when_audit_write_fails(self):
        _, pub1 = self._publish_active(outstanding="12000000", overdue="1000000")
        _, pub2 = self._publish_active(outstanding="24000000", overdue="2000000")
        before = self._snapshot_tables()
        with patch("src.database.publications._append_reactivation_note", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                reactivate_publication(
                    pub1["publication_id"],
                    self.admin_id,
                    expected_current_publication_id=pub2["publication_id"],
                    connection_factory=self.factory,
                )
        self.assertEqual(before, self._snapshot_tables())

    def test_executive_stale_version_checks_detect_rollback(self):
        _, pub1 = self._publish_active(outstanding="15000000", overdue="1500000")
        _, pub2 = self._publish_active(outstanding="28000000", overdue="3000000")
        exec_state = self._session_state(self.exec_id)

        with patch("src.auth.service.get_connection", self.factory):
            monitoring_before = read_monitoring(exec_state, scope="all", connection_factory=self.factory)
            code_v2 = monitoring_before["rows"][0]["financing_code"]
            self.assertEqual(monitoring_before["publication"]["publication_id"], pub2["publication_id"])

        reactivate_publication(
            pub1["publication_id"],
            self.admin_id,
            dataset_kind="active",
            expected_current_publication_id=pub2["publication_id"],
            reason="Uji deteksi stale version eksekutif",
            connection_factory=self.factory,
        )

        with patch("src.auth.service.get_connection", self.factory):
            stale_scope = read_monitoring(
                exec_state,
                scope="all",
                expected_publication_id=pub2["publication_id"],
                connection_factory=self.factory,
            )
            stale_detail = read_monitoring(
                exec_state,
                scope="all",
                detail_code=code_v2,
                connection_factory=self.factory,
            )
            stale_sim = simulate_monitoring_principal(
                exec_state,
                detail_code=code_v2,
                expected_publication_id=pub2["publication_id"],
                months=6,
                start_date=date(2026, 8, 1),
                period_unit="monthly",
                connection_factory=self.factory,
            )
            fresh = read_monitoring(exec_state, scope="all", connection_factory=self.factory)

        self.assertEqual(stale_scope["status"], "stale_scope")
        self.assertEqual(stale_detail["detail_status"], "stale_version")
        self.assertIsNone(stale_detail["detail"])
        self.assertEqual(stale_sim["status"], "stale_version")
        self.assertIsNone(stale_sim["result"])
        self.assertEqual(fresh["publication"]["publication_id"], pub1["publication_id"])
        self.assertEqual(fresh["rows"][0]["outstanding_principal"], Decimal("15000000.00"))


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Dedicated test DB required")
class AdminHistoryRollbackUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = "bi_bmt_test_hist_rb_ui_" + uuid.uuid4().hex[:18]
        create_test_database(cls.db)
        cls.factory = staticmethod(lambda: get_test_connection(database=cls.db))
        cls.data = populate(cls.factory)

    @classmethod
    def tearDownClass(cls):
        from src.database.connection import get_connection
        from tests.mysql_support import test_database_name
        name = test_database_name(cls.db)
        with get_connection(database="information_schema") as conn:
            with conn.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS `{name}`")

    def setUp(self):
        for target in ("src.auth.service.get_connection", "src.auth.admin_actions.get_connection"):
            p = patch(target, self.factory)
            p.start()
            self.addCleanup(p.stop)

    def _open_history(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
        app.text_input[0].set_value(self.data["username"])
        app.text_input[1].set_value(self.data["password"])
        app.form_submit_button[0].click().run()
        app.switch_page("pages/admin/history.py").run()
        self.assertFalse(app.exception)
        return app

    def test_detail_dialog_requires_confirmation_and_reactivates_previous_publication(self):
        app = self._open_history()
        old_id = self.data["old_id"]
        app.session_state["ah_selected"] = old_id
        app.run()
        self.assertFalse(app.exception)

        submit_key = f"ah_rollback_submit_{old_id}"
        confirm_key = f"ah_rollback_confirm_{old_id}"
        reason_key = f"ah_rollback_reason_{old_id}"

        self.assertTrue(app.button(key=submit_key).disabled)
        self.assertFalse(any("hapus" in (b.label or "").lower() for b in app.button))

        app.text_input(key=reason_key).set_value("Uji rollback UI").run()
        app.checkbox(key=confirm_key).set_value(True).run()
        self.assertFalse(app.button(key=submit_key).disabled)

        app.button(key=submit_key).click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("berhasil diaktifkan kembali" in s.value for s in app.success))
        self.assertIsNone(app.session_state["ah_selected"])

        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT publication_id FROM current_publications WHERE dataset_kind='active'")
                self.assertEqual(cursor.fetchone()["publication_id"], self.data["previous_id"])
                cursor.execute("SELECT COUNT(*) AS n FROM dataset_publications")
                self.assertEqual(cursor.fetchone()["n"], 2)

        # Current version (now old_id) must not show rollback button anymore.
        app.session_state["ah_selected"] = old_id
        app.run()
        self.assertFalse(app.exception)
        self.assertFalse(any(b.key == submit_key for b in app.button))

        # Previous current version (current_id) is now eligible to reactivate back.
        current_id = self.data["current_id"]
        app.session_state["ah_selected"] = current_id
        app.run()
        self.assertFalse(app.exception)
        self.assertTrue(app.button(key=f"ah_rollback_submit_{current_id}").disabled)


if __name__ == "__main__":
    unittest.main()
