from decimal import Decimal, localcontext
from functools import partial
import os
import unittest
from unittest.mock import Mock, patch
import uuid

from src.database.active_kpis import KPIDataError, get_active_kpis
from src.database.active_portfolio import current_active_publication
from tests.mysql_support import create_test_database, get_test_connection, test_database_name


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Opt in with dedicated BI_BMT_TEST_DB")
class ActiveKPIMySQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_database_name()
        cls.db_name = "bi_bmt_test_kpis_" + uuid.uuid4().hex
        create_test_database(cls.db_name)
        cls.factory = staticmethod(partial(get_test_connection, database=cls.db_name))
        with cls.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO app_users(username,display_name) VALUES(%s,%s)",
                               ("fixture_" + uuid.uuid4().hex, "Synthetic KPI fixture"))
                cls.actor = cursor.lastrowid
                cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)", (cls.actor,"admin"))
            connection.commit()

    def portfolio(self, rows=None):
        # Synthetic SQL fixtures in test DB only; no production ETL/publication calls.
        rows = rows if rows is not None else [
            ("L", "1000.00", "100.00", "0.00", 0, 0),
            ("KL", "500.00", "30.00", "7.00", 0, 1),
            ("D", "800.00", "20.00", "0.00", 1, 0),
            ("M", "250.00", "50.00", "8.00", 1, 1),
        ]
        with self.factory() as connection:
            with connection.cursor() as cursor:
                ids = []
                for kind in ("reference", "active"):
                    cursor.execute("""INSERT INTO dataset_versions(dataset_kind,report_name,schema_version,
                        mapping_version,validation_rule_version,status) VALUES(%s,%s,%s,%s,%s,%s)""",
                        (kind,uuid.uuid4().hex,"test-schema","test-map","test-rule","ready" if kind=="reference" else "published"))
                    ids.append(cursor.lastrowid)
                reference, dataset = ids
                marketing, sectors = [], []
                for i in range(2):
                    cursor.execute("""INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name)
                        VALUES(%s,%s,%s)""", (reference,str(i),"Synthetic marketing"))
                    marketing.append(cursor.lastrowid)
                    cursor.execute("""INSERT INTO dim_sektor(reference_dataset_version_id,sector_code,sector_name)
                        VALUES(%s,%s,%s)""", (reference,str(i),"Synthetic sector"))
                    sectors.append(cursor.lastrowid)
                cursor.execute("""INSERT INTO source_files(original_filename,stored_path,file_sha256,byte_size)
                    VALUES(%s,%s,%s,%s)""", ("synthetic.xls","synthetic",uuid.uuid4().hex * 2,0))
                source_id = cursor.lastrowid
                for i, (category, original, outstanding, overdue, m, s) in enumerate(rows):
                    cursor.execute("SELECT collectibility_id FROM dim_kolektibilitas WHERE collectibility_code=%s", (category,))
                    found = cursor.fetchone()
                    if found:
                        collectibility_id = found["collectibility_id"]
                    else:
                        cursor.execute("""INSERT INTO dim_kolektibilitas(collectibility_code,collectibility_name,display_order)
                            VALUES(%s,%s,%s)""", (category,"Synthetic unrecognized",99))
                        collectibility_id = cursor.lastrowid
                    cursor.execute("INSERT INTO dim_rekening(source_system_code,account_number,public_code) VALUES(%s,%s,%s)",
                                   ("TEST",uuid.uuid4().hex,uuid.uuid4().hex))
                    account = cursor.lastrowid
                    cursor.execute("""INSERT INTO fact_pembiayaan_aktif(dataset_version_id,account_id,
                        marketing_id,sector_id,collectibility_id,original_principal,outstanding_principal,
                        overdue_principal,model_input_status,source_file_id,source_sheet,source_row_number)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (dataset,account,marketing[m],sectors[s],collectibility_id,Decimal(original),
                         Decimal(outstanding),Decimal(overdue),"ineligible",source_id,"SQLRESULT",i+2))
                cursor.execute("SELECT publication_id FROM current_publications WHERE dataset_kind=%s", ("active",))
                previous = cursor.fetchone()
                cursor.execute("""INSERT INTO dataset_publications(dataset_version_id,reference_dataset_version_id,
                    published_by,previous_publication_id) VALUES(%s,%s,%s,%s)""",
                    (dataset,reference,self.actor,previous["publication_id"] if previous else None))
                publication = cursor.lastrowid
                if previous:
                    cursor.execute("UPDATE current_publications SET publication_id=%s WHERE dataset_kind=%s", (publication,"active"))
                else:
                    cursor.execute("INSERT INTO current_publications(dataset_kind,publication_id) VALUES(%s,%s)", ("active",publication))
            connection.commit()
        return {"publication":publication,"dataset":dataset,"reference":reference,"marketing":marketing,"sectors":sectors}

    def kpis(self, **filters):
        return get_active_kpis(connection_factory=self.factory, **filters)

    def test_00_no_publication_is_not_a_zero_portfolio(self):
        result = self.kpis()
        self.assertEqual(result["status"], "no_publication")
        self.assertIsNone(result["publication"])
        self.assertIsNone(result["kpis"]["active_contracts"])
        self.assertIsNone(result["kpis"]["outstanding_principal"])

    def test_formula_uses_outstanding_not_arrears_or_average_of_ratios(self):
        stored = self.portfolio()
        result = self.kpis()
        self.assertEqual(result["publication"]["dataset_version_id"], stored["dataset"])
        self.assertEqual(result["kpis"], {
            "active_contracts":4,"original_principal":Decimal("2550.00"),
            "outstanding_principal":Decimal("200.00"),"overdue_principal":Decimal("15.00"),
            "contracts_with_arrears":2,"npf_outstanding":Decimal("100.00"),"npf_percent":Decimal("50")})
        self.assertEqual(result["status"], "available")
        self.assertFalse(result["capabilities"]["position_based_features"])
        self.assertEqual(sum(c["contracts"] for c in result["composition"]), 4)
        self.assertEqual(sum(c["outstanding_principal"] for c in result["composition"]), Decimal("200.00"))
        self.assertEqual(sum(c["contract_share_percent"] for c in result["composition"]), Decimal("100"))

    def test_marketing_sector_and_intersection_use_identical_scope(self):
        stored = self.portfolio()
        m, s = stored["marketing"][0], stored["sectors"][0]
        by_marketing = self.kpis(marketing_id=m)
        self.assertEqual(by_marketing["kpis"]["active_contracts"],2)
        self.assertEqual(by_marketing["kpis"]["outstanding_principal"],Decimal("130.00"))
        with localcontext() as ctx:
            ctx.prec = 50
            self.assertEqual(by_marketing["kpis"]["npf_percent"],Decimal(30)/Decimal(130)*100)
        by_sector = self.kpis(sector_id=s)
        self.assertEqual(by_sector["kpis"]["outstanding_principal"],Decimal("120.00"))
        self.assertEqual(by_sector["kpis"]["npf_outstanding"],Decimal("20.00"))
        both = self.kpis(marketing_id=m,sector_id=s)
        self.assertEqual(both["filters"],{"marketing_id":m,"sector_id":s})
        self.assertEqual(both["kpis"]["active_contracts"],1)
        self.assertEqual(both["kpis"]["npf_percent"],Decimal("0"))

    def test_empty_filter_is_distinct_from_zero_outstanding(self):
        self.portfolio()
        result = self.kpis(marketing_id=9223372036854775807)
        self.assertEqual(result["status"],"empty_selection")
        self.assertIsNotNone(result["publication"])
        self.assertEqual(result["kpis"]["active_contracts"],0)
        self.assertEqual(result["kpis"]["outstanding_principal"],Decimal("0.00"))
        self.assertIsNone(result["kpis"]["npf_percent"])
        self.assertEqual(result["npf_reason"],"empty_selection")

    def test_zero_denominator_has_none_npf_and_reason(self):
        self.portfolio([("KL","100.00","0.00","1.00",0,0)])
        result = self.kpis()
        self.assertEqual(result["status"],"available")
        self.assertEqual(result["kpis"]["active_contracts"],1)
        self.assertIsNone(result["kpis"]["npf_percent"])
        self.assertEqual(result["npf_reason"],"zero_outstanding")
        self.assertFalse(result["availability"]["npf"])
        kl = next(c for c in result["composition"] if c["code"]=="KL")
        self.assertEqual(kl["contract_share_percent"],Decimal("100"))
        self.assertIsNone(kl["outstanding_share_percent"])

    def test_unknown_retains_amounts_but_does_not_claim_complete_npf(self):
        self.portfolio([("KL","80.00","60.00","3.00",0,0),
                        ("UNKNOWN","50.00","30.00","0.00",1,0),
                        ("UNRECOGNIZED","10.00","10.00","0.00",1,1)])
        result = self.kpis()
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["unknown_collectibility_contracts"],2)
        self.assertEqual(result["kpis"]["outstanding_principal"],Decimal("100.00"))
        self.assertEqual(result["kpis"]["npf_outstanding"],Decimal("60.00"))
        self.assertIsNone(result["kpis"]["npf_percent"])
        self.assertEqual(result["npf_reason"],"unknown_collectibility")
        unknown = next(c for c in result["composition"] if c["code"]=="UNKNOWN")
        self.assertEqual(unknown["contracts"],2)
        self.assertEqual(unknown["outstanding_share_percent"],Decimal("40"))

    def test_publication_change_mid_request_cannot_mix_versions(self):
        first = self.portfolio()
        switched = []

        def change_after_selection(cursor):
            pinned = current_active_publication(cursor)
            switched.append(self.portfolio([("M","10.00","9.00","1.00",0,0)]))
            return pinned

        with patch("src.database.active_kpis.current_active_publication",side_effect=change_after_selection) as read:
            result = self.kpis()
            self.assertEqual(read.call_count,1)
        self.assertEqual(result["publication"]["publication_id"],first["publication"])
        self.assertEqual(result["kpis"]["outstanding_principal"],Decimal("200.00"))
        following = self.kpis()
        self.assertEqual(following["publication"]["publication_id"],switched[0]["publication"])
        self.assertEqual(following["kpis"]["outstanding_principal"],Decimal("9.00"))

    def test_kpi_reader_is_read_only_at_database_level(self):
        self.portfolio()
        real = current_active_publication

        def attempted_write(cursor):
            cursor.execute("UPDATE dataset_versions SET report_name=%s WHERE dataset_kind=%s",("forbidden","active"))
            return real(cursor)

        import pymysql
        with patch("src.database.active_kpis.current_active_publication",side_effect=attempted_write):
            with self.assertRaises(pymysql.MySQLError) as error:
                self.kpis()
            self.assertEqual(error.exception.args[0],1792)

    def test_mismatched_dictionary_is_rejected_without_silent_row_loss(self):
        first = self.portfolio()
        second = self.portfolio()
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("UPDATE fact_pembiayaan_aktif SET marketing_id=%s WHERE dataset_version_id=%s",
                               (first["marketing"][0],second["dataset"]))
            connection.commit()
        with self.assertRaises(KPIDataError):
            self.kpis()

    def test_dashboard_context_hides_zero_count_and_sorts_fallbacks_last_across_active_services(self):
        from src.database.concentration_analysis import get_concentration_analysis
        from src.database.marketing_analysis import get_marketing_analysis
        from src.database.maturity import get_maturity

        stored = self.portfolio([
            ("L", "10000000", "8000000", "0", 0, 0),
            ("M", "20000000", "15000000", "5000000", 1, 1),
        ])
        with self.factory() as connection, connection.cursor() as cursor:
            cursor.execute("UPDATE dim_marketing SET marketing_name='Zaki' WHERE marketing_id=%s", (stored["marketing"][0],))
            cursor.execute("UPDATE dim_marketing SET marketing_name='Arif' WHERE marketing_id=%s", (stored["marketing"][1],))
            cursor.execute("UPDATE dim_sektor SET sector_name='Perdagangan' WHERE sector_id=%s", (stored["sectors"][0],))
            cursor.execute("UPDATE dim_sektor SET sector_name='Agribisnis' WHERE sector_id=%s", (stored["sectors"][1],))
            # Insert 0-contract unmapped fallback rows ('Belum terpetakan' starts with 'B', before 'Zaki'/'Perdagangan')
            # plus a 0-contract mapped marketing.
            cursor.execute(
                "INSERT INTO dim_marketing (reference_dataset_version_id, marketing_code, marketing_name, mapping_status) "
                "VALUES (%s, 'UNM_M', 'Belum terpetakan', 'unmapped')",
                (stored["reference"],),
            )
            unmapped_m = cursor.lastrowid
            cursor.execute(
                "INSERT INTO dim_marketing (reference_dataset_version_id, marketing_code, marketing_name, mapping_status) "
                "VALUES (%s, 'ZERO_M', 'Kosong', 'mapped')",
                (stored["reference"],),
            )
            cursor.execute(
                "INSERT INTO dim_sektor (reference_dataset_version_id, sector_code, sector_name, mapping_status) "
                "VALUES (%s, 'UNM_S', 'Belum terpetakan', 'unmapped')",
                (stored["reference"],),
            )
            unmapped_s = cursor.lastrowid
            connection.commit()

        readers = (
            lambda **kw: get_active_kpis(include_context=True, connection_factory=self.factory, **kw),
            lambda **kw: get_maturity(connection_factory=self.factory, **kw),
            lambda **kw: get_concentration_analysis(connection_factory=self.factory, **kw),
            lambda **kw: get_marketing_analysis(connection_factory=self.factory, **kw),
        )
        # 1. Zero-contract options must be hidden; active user filters must NOT shrink dropdown options.
        for reader in readers:
            base_ctx = reader()["context"]
            self.assertEqual([x["label"] for x in base_ctx["marketing"]], ["Arif", "Zaki"])
            self.assertEqual([x["label"] for x in base_ctx["sectors"]], ["Agribisnis", "Perdagangan"])
            filtered_ctx = reader(marketing_id=stored["marketing"][0])["context"]
            self.assertEqual(filtered_ctx["marketing"], base_ctx["marketing"])
            self.assertEqual(filtered_ctx["sectors"], base_ctx["sectors"])

        # 2. When a contract uses 'Belum terpetakan', it appears strictly at the very bottom across all 4 services.
        with self.factory() as connection, connection.cursor() as cursor:
            cursor.execute(
                "SELECT account_id, collectibility_id, source_file_id FROM fact_pembiayaan_aktif "
                "WHERE dataset_version_id=%s LIMIT 1",
                (stored["dataset"],),
            )
            sample = cursor.fetchone()
            cursor.execute(
                "INSERT INTO dim_rekening(source_system_code,account_number,public_code) VALUES(%s,%s,%s)",
                ("TEST", uuid.uuid4().hex, uuid.uuid4().hex),
            )
            extra_acc = cursor.lastrowid
            cursor.execute(
                "INSERT INTO fact_pembiayaan_aktif(dataset_version_id,account_id,marketing_id,sector_id,"
                "collectibility_id,original_principal,outstanding_principal,overdue_principal,"
                "model_input_status,source_file_id,source_sheet,source_row_number) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'ineligible',%s,'SQLRESULT',99)",
                (stored["dataset"], extra_acc, unmapped_m, unmapped_s, sample["collectibility_id"],
                 Decimal("5000000"), Decimal("5000000"), Decimal("0"), sample["source_file_id"]),
            )
            connection.commit()

        for reader in readers:
            ctx = reader()["context"]
            self.assertEqual([x["label"] for x in ctx["marketing"]], ["Arif", "Zaki", "Belum terpetakan"])
            self.assertEqual([x["label"] for x in ctx["sectors"]], ["Agribisnis", "Perdagangan", "Belum terpetakan"])


class FilterValidationTests(unittest.TestCase):
    def test_invalid_ids_are_rejected_before_connecting(self):
        factory = Mock(side_effect=AssertionError("should not connect"))
        for value in (True,0,-1,"1 OR 1=1",1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                get_active_kpis(marketing_id=value,connection_factory=factory)
        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
