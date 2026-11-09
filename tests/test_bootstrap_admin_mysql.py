from concurrent.futures import ThreadPoolExecutor
from functools import partial
import os
import secrets
from threading import Barrier
import unittest
from unittest.mock import patch
import uuid

import pymysql

from src.auth.passwords import hash_password, verify_password
from src.database.bootstrap_admin import BootstrapError, bootstrap_first_admin
from tests.mysql_support import create_test_database, get_test_connection, test_database_name


@unittest.skipUnless(os.getenv("BI_BMT_MYSQL_TESTS") == "1", "Opt in with a dedicated BI_BMT_TEST_DB")
class BootstrapMySQLTests(unittest.TestCase):
    def setUp(self):
        test_database_name()  # Explicit opt-in database must also be safe.
        self.db_name = "bi_bmt_test_bootstrap_" + uuid.uuid4().hex
        create_test_database(self.db_name)
        self.factory = partial(get_test_connection, database=self.db_name)
        self.password = secrets.token_urlsafe(32)
        self.username = "operator_" + uuid.uuid4().hex

    def create(self, username=None):
        return bootstrap_first_admin(username or self.username, "Petugas terotorisasi", self.password,
                                     connection_factory=self.factory)

    def state(self):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT user_id,username,password_hash,display_name,is_active FROM app_users ORDER BY user_id")
                users = cursor.fetchall()
                cursor.execute("SELECT user_id,role_code FROM app_user_roles ORDER BY user_id,role_code")
                return users, cursor.fetchall()

    def seed_existing(self, *, role="executive", active=True):
        with self.factory() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""INSERT INTO app_users(username,password_hash,display_name,is_active)
                    VALUES(%s,%s,%s,%s)""", (self.username, hash_password(self.password), "Synthetic fixture", active))
                user_id = cursor.lastrowid
                cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)", (user_id, role))
            connection.commit()

    def test_first_admin_is_active_with_only_admin_role_and_verifiable_hash(self):
        user_id = self.create()
        users, roles = self.state()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["user_id"], user_id)
        self.assertEqual(users[0]["is_active"], 1)
        self.assertTrue(users[0]["password_hash"].startswith("$argon2id$"))
        self.assertTrue(verify_password(users[0]["password_hash"], self.password))
        self.assertEqual(roles, [{"user_id": user_id, "role_code": "admin"}])

    def test_active_admin_blocks_a_second_bootstrap_without_mutation(self):
        self.create()
        before = self.state()
        with self.assertRaises(BootstrapError) as error:
            self.create("operator_" + uuid.uuid4().hex)
        self.assertEqual(error.exception.code, "ACTIVE_ADMIN_EXISTS")
        self.assertTrue(before == self.state())

    def test_duplicate_username_cannot_change_password_or_promote_executive(self):
        self.seed_existing()
        before = self.state()
        with self.assertRaises(BootstrapError) as error:
            self.create(self.username.upper())  # Existing case-insensitive DB uniqueness.
        self.assertEqual(error.exception.code, "USERNAME_EXISTS")
        self.assertTrue(before == self.state())

    def test_existing_inactive_admin_username_is_not_reactivated(self):
        self.seed_existing(role="admin", active=False)
        before = self.state()
        with self.assertRaises(BootstrapError):
            self.create()
        self.assertTrue(before == self.state())

    def test_inactive_admin_does_not_prevent_a_different_first_active_admin(self):
        self.seed_existing(role="admin", active=False)
        created = self.create("operator_" + uuid.uuid4().hex)
        users, _ = self.state()
        self.assertEqual(sum(row["is_active"] for row in users), 1)
        self.assertTrue(any(row["user_id"] == created and row["is_active"] == 1 for row in users))

    def test_role_insert_failure_rolls_back_user_insert(self):
        def invalid_role(cursor, user_id):
            cursor.execute("INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)", (user_id, "INVALID_TEST_ROLE"))

        with patch("src.database.bootstrap_admin._insert_admin_role", side_effect=invalid_role):
            with self.assertRaises(pymysql.MySQLError):
                self.create()
        users, roles = self.state()
        self.assertEqual(len(users), 0)
        self.assertEqual(len(roles), 0)

    def test_two_concurrent_bootstraps_create_exactly_one_active_admin(self):
        barrier = Barrier(2)

        def worker():
            barrier.wait(timeout=10)
            try:
                self.create("operator_" + uuid.uuid4().hex)
                return "created"
            except BootstrapError as error:
                return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: worker(), range(2)))
        self.assertEqual(sorted(outcomes), ["ACTIVE_ADMIN_EXISTS", "created"])
        users, roles = self.state()
        self.assertEqual(len(users), 1)
        self.assertEqual(len(roles), 1)


if __name__ == "__main__":
    unittest.main()
