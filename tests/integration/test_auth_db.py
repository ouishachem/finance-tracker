"""Интеграционные тесты регистрации и авторизации с тестовой БД (TC-01–TC-10)."""

import unittest

import support
from finance_app.auth import DEFAULT_CATEGORIES, AuthError, AuthService


class RegistrationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = support.fresh_test_database()
        self.auth = AuthService(self.db)

    def test_tc01_user_and_categories_saved(self):
        user = self.auth.register("student", "secret1", "secret1")
        with self.db.connection() as conn:
            row = conn.execute("SELECT login FROM users WHERE id = ?", (user.id,)).fetchone()
            count = conn.execute("SELECT COUNT(*) FROM categories WHERE user_id = ?",
                                 (user.id,)).fetchone()[0]
        self.assertEqual(row["login"], "student")
        self.assertEqual(count, sum(len(v) for v in DEFAULT_CATEGORIES.values()))

    def test_tc02_duplicate_login_rejected_case_insensitive(self):
        self.auth.register("student", "secret1", "secret1")
        for login in ("student", "STUDENT"):
            with self.subTest(login=login), self.assertRaisesRegex(AuthError, "уже существует"):
                self.auth.register(login, "other22", "other22")
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)

    def test_tc03_mismatch_creates_nothing(self):
        with self.assertRaises(AuthError):
            self.auth.register("student", "secret1", "secret2")
        with self.db.connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)

    def test_tc10_password_stored_as_salted_hash(self):
        self.auth.register("first", "secret1", "secret1")
        self.auth.register("second", "secret1", "secret1")
        with self.db.connection() as conn:
            rows = conn.execute("SELECT password_hash, salt FROM users").fetchall()
        self.assertTrue(all("secret1" not in r["password_hash"] for r in rows))
        self.assertNotEqual(rows[0]["password_hash"], rows[1]["password_hash"])
        self.assertNotEqual(rows[0]["salt"], rows[1]["salt"])


class LoginIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = support.fresh_test_database()
        self.auth = AuthService(self.db)
        self.registered = self.auth.register("student", "secret1", "secret1")

    def test_tc06_login_success(self):
        self.assertEqual(self.auth.login("student", "secret1"), self.registered)
        self.assertEqual(self.auth.login(" Student ", "secret1").id, self.registered.id)

    def test_tc07_wrong_password(self):
        with self.assertRaisesRegex(AuthError, "Неверный логин или пароль"):
            self.auth.login("student", "Secret1")

    def test_tc08_unknown_login(self):
        with self.assertRaisesRegex(AuthError, "Неверный логин или пароль"):
            self.auth.login("ghost", "secret1")

    def test_tc09_empty_fields(self):
        with self.assertRaisesRegex(AuthError, "Введите логин и пароль"):
            self.auth.login("", "")


if __name__ == "__main__":
    unittest.main()
