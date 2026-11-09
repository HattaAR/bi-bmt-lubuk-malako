import contextlib
import getpass
import io
import secrets
import unittest
from unittest.mock import patch

from src.auth.bootstrap_admin import main


class BootstrapCLITests(unittest.TestCase):
    def test_interactive_inputs_password_is_hidden_confirmed_and_not_logged(self):
        password = secrets.token_urlsafe(32)
        with patch("src.auth.bootstrap_admin.sys.stdin.isatty", return_value=True), \
                patch("builtins.input", side_effect=["operator_" + secrets.token_hex(6), "Petugas nyata"]), \
                patch("src.auth.bootstrap_admin.getpass.getpass", side_effect=[password, password]) as hidden, \
                patch("src.auth.bootstrap_admin.bootstrap_first_admin", return_value=17) as create, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([]), 0)
            self.assertEqual(hidden.call_count, 2)
            self.assertTrue(create.call_args.args[2] == password)
            self.assertNotIn(password, output.getvalue())
            self.assertIn("17", output.getvalue())

    def test_mismatch_or_getpass_fallback_never_creates_user(self):
        for mode in ("mismatch", "fallback"):
            password = secrets.token_urlsafe(32)
            effect = [password, secrets.token_urlsafe(32)] if mode == "mismatch" else getpass.GetPassWarning("hidden unavailable")
            with patch("src.auth.bootstrap_admin.sys.stdin.isatty", return_value=True), \
                    patch("builtins.input", side_effect=["operator_" + secrets.token_hex(6), "Petugas nyata"]), \
                    patch("src.auth.bootstrap_admin.getpass.getpass", side_effect=effect), \
                    patch("src.auth.bootstrap_admin.bootstrap_first_admin") as create, \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([]), 1)
                create.assert_not_called()
                self.assertNotIn(password, output.getvalue())

    def test_noninteractive_input_is_rejected_before_prompt(self):
        with patch("src.auth.bootstrap_admin.sys.stdin.isatty", return_value=False), \
                patch("builtins.input") as prompt, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([]), 1)
            prompt.assert_not_called()

    def test_password_argument_is_not_supported(self):
        secret = secrets.token_urlsafe(32)
        with contextlib.redirect_stderr(io.StringIO()) as output, self.assertRaises(SystemExit) as error:
            main(["--password", secret])
        self.assertEqual(error.exception.code, 2)
        self.assertNotIn(secret, output.getvalue())


if __name__ == "__main__":
    unittest.main()
