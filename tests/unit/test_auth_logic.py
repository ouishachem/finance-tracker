"""Модульные тесты логики авторизации без настоящей БД (TC-01–TC-10).

База данных заменена заглушкой (unittest.mock), поэтому проверяется только бизнес-логика.
"""

import unittest
from contextlib import contextmanager
from unittest.mock import MagicMock

import support  # noqa: F401
from finance_app.auth import AuthError, AuthService, User, hash_password, verify_password


def fake_db(row=None):
    """Заглушка Database: execute().fetchone() возвращает заданную строку."""
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = row
    conn.execute.return_value.lastrowid = 7
    db = MagicMock()

    @contextmanager
    def connection():
        yield conn

    db.connection = connection
    return db, conn


class PasswordHashTests(unittest.TestCase):
    def test_tc10_hash_is_not_plain_and_depends_on_salt(self):
        first = hash_password("secret1", "00" * 16)
        second = hash_password("secret1", "11" * 16)
        self.assertNotIn("secret1", first)
        self.assertEqual(len(first), 64)
        self.assertNotEqual(first, second)

    def test_tc10_verify_password(self):
        salt = "ab" * 16
        stored = hash_password("secret1", salt)
        self.assertTrue(verify_password("secret1", salt, stored))
        self.assertFalse(verify_password("secret2", salt, stored))


class RegisterLogicTests(unittest.TestCase):
    def test_tc01_register_inserts_user_and_default_categories(self):
        db, conn = fake_db()
        user = AuthService(db).register("student", "secret1", "secret1")
        self.assertEqual(user, User(7, "student"))
        sql, params = conn.execute.call_args[0]
        self.assertIn("INSERT INTO users", sql)
        self.assertNotEqual(params[1], "secret1")  # в БД уходит хэш, а не пароль
        conn.executemany.assert_called_once()

    def test_tc03_passwords_must_match(self):
        db, conn = fake_db()
        with self.assertRaisesRegex(AuthError, "не совпадают"):
            AuthService(db).register("student", "secret1", "secret2")
        conn.execute.assert_not_called()

    def test_tc04_tc05_invalid_data_stops_before_db(self):
        db, conn = fake_db()
        for login, password in [("ab", "secret1"), ("student", "short")]:
            with self.subTest(login=login), self.assertRaises(AuthError):
                AuthService(db).register(login, password, password)
        conn.execute.assert_not_called()


class LoginLogicTests(unittest.TestCase):
    def setUp(self):
        self.salt = "cd" * 16
        self.row = {"id": 3, "login": "student", "salt": self.salt,
                    "password_hash": hash_password("secret1", self.salt)}

    def test_tc06_correct_password(self):
        db, _ = fake_db(self.row)
        self.assertEqual(AuthService(db).login("student", "secret1"), User(3, "student"))

    def test_tc07_wrong_password(self):
        db, _ = fake_db(self.row)
        with self.assertRaisesRegex(AuthError, "Неверный логин или пароль"):
            AuthService(db).login("student", "wrong1")

    def test_tc08_unknown_login_same_message(self):
        db, _ = fake_db(None)
        with self.assertRaisesRegex(AuthError, "Неверный логин или пароль"):
            AuthService(db).login("nobody", "secret1")

    def test_tc09_empty_fields(self):
        db, conn = fake_db(self.row)
        for login, password in [("", "secret1"), ("student", ""), ("  ", "")]:
            with self.subTest(login=login), self.assertRaisesRegex(AuthError, "Введите"):
                AuthService(db).login(login, password)
        conn.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
