"""Модульные тесты проверки ввода и форматирования (TC-04, TC-05, TC-11, TC-12, TC-24, TC-30)."""

import unittest
from datetime import date

import support  # noqa: F401  (добавляет корень проекта в sys.path)
from finance_app.validators import (
    ValidationError, format_amount, format_date, month_bounds, month_title, parse_amount,
    parse_date, shift_month, validate_category_name, validate_comment, validate_login,
    validate_password,
)


class LoginValidationTests(unittest.TestCase):
    def test_tc05_valid_login_is_trimmed(self):
        self.assertEqual(validate_login("  student_01 "), "student_01")

    def test_tc05_invalid_logins_rejected(self):
        for login in ["", "ab", "иван", "user name", "a" * 33, "user!"]:
            with self.subTest(login=login), self.assertRaises(ValidationError):
                validate_login(login)


class PasswordValidationTests(unittest.TestCase):
    def test_tc04_strong_password_accepted(self):
        self.assertEqual(validate_password("secret1"), "secret1")

    def test_tc04_weak_passwords_rejected(self):
        for password in ["", "a1b2", "abcdefgh", "12345678"]:
            with self.subTest(password=password), self.assertRaises(ValidationError):
                validate_password(password)


class AmountTests(unittest.TestCase):
    def test_tc11_valid_amounts_converted_to_cents(self):
        cases = {"1500": 150000, "99,9": 9990, "1 234,50": 123450, "0.01": 1, "7.05": 705}
        for text, cents in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_amount(text), cents)

    def test_tc11_invalid_amounts_rejected(self):
        for text in ["", "abc", "-5", "0", "0,00", "1,234,5", "10.999", "1e5", "2000000000"]:
            with self.subTest(text=text), self.assertRaises(ValidationError):
                parse_amount(text)

    def test_tc30_format_amount(self):
        self.assertEqual(format_amount(123450), "1 234,50 ₽")
        self.assertEqual(format_amount(-5), "-0,05 ₽")
        self.assertEqual(format_amount(100000000, with_currency=False), "1 000 000,00")


class DateTests(unittest.TestCase):
    def test_tc12_supported_formats(self):
        self.assertEqual(parse_date("05.12.2026"), date(2026, 12, 5))
        self.assertEqual(parse_date("2026-12-05"), date(2026, 12, 5))

    def test_tc12_invalid_dates_rejected(self):
        for text in ["", "32.01.2026", "29.02.2025", "2026/12/05", "вчера"]:
            with self.subTest(text=text), self.assertRaises(ValidationError):
                parse_date(text)

    def test_tc12_format_date(self):
        self.assertEqual(format_date("2026-01-09"), "09.01.2026")
        self.assertEqual(format_date(date(2026, 12, 31)), "31.12.2026")


class MonthTests(unittest.TestCase):
    def test_tc24_month_bounds(self):
        self.assertEqual(month_bounds("2026-02"), ("2026-02-01", "2026-02-28"))
        self.assertEqual(month_bounds("2028-02"), ("2028-02-01", "2028-02-29"))
        self.assertEqual(month_bounds("2026-12"), ("2026-12-01", "2026-12-31"))

    def test_tc24_shift_month_across_year(self):
        self.assertEqual(shift_month("2026-12", 1), "2027-01")
        self.assertEqual(shift_month("2026-01", -1), "2025-12")
        self.assertEqual(shift_month("2026-06", -18), "2024-12")

    def test_tc24_month_title(self):
        self.assertEqual(month_title("2026-12"), "Декабрь 2026")


class OtherFieldTests(unittest.TestCase):
    def test_tc18_category_name(self):
        self.assertEqual(validate_category_name("  Кафе "), "Кафе")
        with self.assertRaises(ValidationError):
            validate_category_name("   ")
        with self.assertRaises(ValidationError):
            validate_category_name("x" * 41)

    def test_tc13_comment_length(self):
        self.assertEqual(validate_comment(" обед "), "обед")
        with self.assertRaises(ValidationError):
            validate_comment("x" * 201)


if __name__ == "__main__":
    unittest.main()
