import contextlib
from decimal import Decimal
import io
import json
import unittest
from unittest.mock import patch

import pymysql

from src.database.check_active_kpis import main


class ActiveKPICLITests(unittest.TestCase):
    def test_filters_are_forwarded_and_decimals_are_serialized_as_text(self):
        result = {"status":"available","kpis":{"outstanding_principal":Decimal("123.45")}}
        with patch("src.database.check_active_kpis.get_active_kpis",return_value=result) as reader, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--marketing-id","11","--sector-id","12"]),0)
        reader.assert_called_once_with(marketing_id=11,sector_id=12)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["kpis"]["outstanding_principal"],"123.45")
        self.assertEqual(payload["mode"],"read_only")

    def test_no_publication_is_a_valid_read_result(self):
        with patch("src.database.check_active_kpis.get_active_kpis",return_value={"status":"no_publication"}), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([]),0)
        self.assertEqual(json.loads(output.getvalue())["status"],"no_publication")

    def test_driver_message_is_not_echoed(self):
        with patch("src.database.check_active_kpis.get_active_kpis",
                   side_effect=pymysql.OperationalError(1045,"sensitive account credential")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main([]),1)
        self.assertNotIn("sensitive account credential",output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["mysql_code"],1045)


if __name__ == "__main__":
    unittest.main()
