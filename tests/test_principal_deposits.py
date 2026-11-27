from datetime import date
from unittest import TestCase
from unittest.mock import Mock, patch

from src.database.principal_deposits import recent_deposits


class DepositAvailabilityTests(TestCase):
    def setUp(self):
        self.cursor = Mock()
        self.start = date(2024, 1, 1)
        self.publication = dict(publication_id=1, position_date=date(2024, 3, 1),
                                position_date_status="confirmed")

    def test_default_and_production_targets_skip_ledger(self):
        for target in ("", "bi_bmt"):
            with patch.dict("os.environ", BI_BMT_DEPOSIT_TEST_DATABASE=target):
                self.assertIsNone(recent_deposits(self.cursor, self.publication, 1, self.start))
        self.cursor.execute.assert_not_called()

    @patch.dict("os.environ", BI_BMT_DEPOSIT_TEST_DATABASE="bi_bmt_test_deposits")
    def test_unconfirmed_or_invalid_period_skips_ledger(self):
        for status, start in (("unknown", self.start), ("confirmed", None), ("confirmed", date(2025, 1, 1))):
            self.assertIsNone(recent_deposits(self.cursor, dict(self.publication, position_date_status=status), 1, start))
        self.cursor.execute.assert_not_called()

    @patch.dict("os.environ", BI_BMT_DEPOSIT_TEST_DATABASE="bi_bmt_test_deposits")
    def test_connection_must_match_even_if_environment_is_enabled(self):
        self.cursor.fetchone.return_value = {"db": "bi_bmt"}
        self.assertIsNone(recent_deposits(self.cursor, self.publication, 1, self.start))
        self.cursor.execute.assert_called_once_with("SELECT DATABASE() AS db")
