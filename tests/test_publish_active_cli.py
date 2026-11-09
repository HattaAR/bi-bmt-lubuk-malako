import contextlib
import io
import unittest
from unittest.mock import patch

import pymysql

from src.etl.publish_active import main


class PublishCLITests(unittest.TestCase):
    def test_default_preview_does_not_call_publish(self):
        with patch("src.etl.publish_active.preview_active_candidate", return_value={"mode": "preview"}) as preview, \
                patch("src.etl.publish_active.publish_active_candidate") as publish, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--candidate-id", "123"]), 0)
            self.assertEqual(preview.call_args.args, (123,))
            publish.assert_not_called()
            self.assertIn("preview", output.getvalue())

    def test_publish_requires_explicit_actor_before_any_connection(self):
        with patch("src.etl.publish_active.publish_active_candidate") as publish, \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            main(["--candidate-id", "123", "--publish"])
        self.assertEqual(caught.exception.code, 2)
        publish.assert_not_called()

    def test_mysql_error_does_not_echo_sensitive_driver_message(self):
        with patch("src.etl.publish_active.preview_active_candidate",
                   side_effect=pymysql.OperationalError(1045, "sensitive-password-account")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--candidate-id", "123"]), 1)
            self.assertNotIn("sensitive-password-account", output.getvalue())
            self.assertIn("1045", output.getvalue())


if __name__ == "__main__":
    unittest.main()
