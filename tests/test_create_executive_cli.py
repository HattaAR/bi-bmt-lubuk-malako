import contextlib
import getpass
import io
import secrets
import unittest
from unittest.mock import patch

from src.auth.create_executive import main


class ExecutiveCLITests(unittest.TestCase):
    def test_passwords_hidden_and_not_printed(self):
        admin_password, password = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        with patch("src.auth.create_executive.sys.stdin.isatty", return_value=True), \
                patch("builtins.input", side_effect=["synthetic_admin", "synthetic_executive", "Pimpinan sintetis"]), \
                patch("src.auth.create_executive.getpass.getpass", side_effect=[admin_password,password,password]) as hidden, \
                patch("src.auth.create_executive.create_executive", return_value=19) as create, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([]), 0)
            self.assertEqual(hidden.call_count, 3)
            self.assertTrue(create.call_args.args[1] == admin_password)
            self.assertTrue(create.call_args.args[4] == password)
            self.assertNotIn(admin_password, output.getvalue())
            self.assertNotIn(password, output.getvalue())

    def test_confirmation_or_hidden_input_failure_never_creates_account(self):
        for mode in ("mismatch", "fallback"):
            password = secrets.token_urlsafe(32)
            effect = [password,password,secrets.token_urlsafe(32)] if mode == "mismatch" else getpass.GetPassWarning()
            with patch("src.auth.create_executive.sys.stdin.isatty", return_value=True), \
                    patch("builtins.input", side_effect=["synthetic_admin","synthetic_executive","Pimpinan"]), \
                    patch("src.auth.create_executive.getpass.getpass", side_effect=effect), \
                    patch("src.auth.create_executive.create_executive") as create, \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([]), 1)
                self.assertFalse(create.called)
                self.assertNotIn(password, output.getvalue())

    def test_noninteractive_and_secret_arguments_are_rejected(self):
        with patch("src.auth.create_executive.sys.stdin.isatty", return_value=False), \
                patch("builtins.input") as prompt, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([]), 1)
            prompt.assert_not_called()
        secret = secrets.token_urlsafe(32)
        with contextlib.redirect_stderr(io.StringIO()) as output, self.assertRaises(SystemExit):
            main(["--password",secret])
        self.assertNotIn(secret, output.getvalue())


if __name__ == "__main__":
    unittest.main()
