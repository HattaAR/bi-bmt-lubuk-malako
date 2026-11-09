import secrets
import unittest

from src.auth.passwords import hash_password, verify_password


class PasswordTests(unittest.TestCase):
    def test_argon2id_salted_hash_and_verification(self):
        password = secrets.token_urlsafe(32)
        first, second = hash_password(password), hash_password(password)
        self.assertTrue(first.startswith("$argon2id$"))
        self.assertTrue(first != second and first != password)
        self.assertLessEqual(len(first), 255)
        self.assertTrue(verify_password(first, password))
        self.assertFalse(verify_password(first, secrets.token_urlsafe(32)))

    def test_unicode_and_boundary_spaces_are_preserved(self):
        password = " " + secrets.token_urlsafe(24) + "\u00e9 "
        encoded = hash_password(password)
        self.assertTrue(verify_password(encoded, password))
        self.assertFalse(verify_password(encoded, password.strip()))

    def test_missing_or_invalid_hash_returns_false(self):
        password = secrets.token_urlsafe(32)
        for encoded in (None, "", "invalid", "$argon2id$invalid"):
            with self.subTest(encoded=encoded):
                self.assertFalse(verify_password(encoded, password))

    def test_empty_short_or_oversized_password_is_rejected_without_echo(self):
        for password in ("", " " * 15, secrets.token_urlsafe(3), secrets.token_urlsafe(1100)):
            with self.assertRaises(ValueError) as error:
                hash_password(password)
            if password:
                self.assertNotIn(password, str(error.exception))


if __name__ == "__main__":
    unittest.main()
