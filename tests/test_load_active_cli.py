import contextlib
import io
import unittest
from unittest.mock import patch

from src.etl.load_active import main
from test_active_candidate import CandidateFixture


class CLITests(CandidateFixture):
    def test_default_and_explicit_dry_run_never_connect_to_mysql(self):
        candidate = self.prepare()
        for args in ([], ["--dry-run"]):
            with self.subTest(args=args), patch("src.etl.load_active.prepare_candidate", return_value=candidate), \
                    patch("src.database.active_candidates.load_candidate", side_effect=AssertionError("DB accessed")), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(args), 0)
                self.assertIn('"dry_run": true', output.getvalue())
                self.assertNotIn("0000123", output.getvalue())

    def test_mysql_error_output_does_not_include_driver_message(self):
        import pymysql
        candidate = self.prepare()
        with patch("src.etl.load_active.prepare_candidate", return_value=candidate), \
                patch("src.database.active_candidates.load_candidate",
                      side_effect=pymysql.IntegrityError(1062, "secret-account-password")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--load"]), 1)
            self.assertNotIn("secret-account-password", output.getvalue())
            self.assertIn("1062", output.getvalue())


if __name__ == "__main__":
    unittest.main()
