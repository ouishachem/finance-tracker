"""Интеграционные тесты операций, категорий и поиска с тестовой БД (TC-13–TC-23)."""

import unittest
from datetime import date

import support
from finance_app.auth import AuthService
from finance_app.transactions import TransactionFilter, TransactionService
from finance_app.validators import ValidationError


class TransactionsIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = support.fresh_test_database()
        user = AuthService(self.db).register("student", "secret1", "secret1")
        self.service = TransactionService(self.db, user.id)
        self.cat = {c.name: c.id for c in self.service.list_categories()}

    def add(self, name, amount, day, comment=""):
        return self.service.add_transaction(self.cat[name], amount, day, comment)

    def test_tc13_add_and_read(self):
        new_id = self.add("Продукты", "1 250,50", "05.12.2026", "Магнит")
        saved = self.service.get_transaction(new_id)
        self.assertEqual((saved.category_name, saved.kind, saved.amount_cents, saved.op_date,
                          saved.comment),
                         ("Продукты", "expense", 125050, "2026-12-05", "Магнит"))

    def test_tc13_invalid_input_not_saved(self):
        with self.assertRaises(ValidationError):
            self.add("Продукты", "-100", "05.12.2026")
        self.assertEqual(self.service.search(TransactionFilter()), [])

    def test_tc14_update(self):
        new_id = self.add("Продукты", "100", "05.12.2026")
        self.service.update_transaction(new_id, self.cat["Зарплата"], "40000", "06.12.2026",
                                        "аванс")
        saved = self.service.get_transaction(new_id)
        self.assertEqual((saved.kind, saved.amount_cents, saved.op_date, saved.comment),
                         ("income", 4_000_000, "2026-12-06", "аванс"))

    def test_tc15_delete_and_undo(self):
        new_id = self.add("Транспорт", "60", "05.12.2026", "метро")
        deleted = self.service.delete_transaction(new_id)
        self.assertIsNone(self.service.get_transaction(new_id))
        self.service.restore_transaction(deleted)
        self.assertEqual(self.service.get_transaction(new_id), deleted)

    def test_tc16_category_required_and_owned(self):
        other = AuthService(self.db).register("other", "secret2", "secret2")
        foreign = TransactionService(self.db, other.id).list_categories()[0].id
        for category_id in (None, foreign, 99999):
            with self.subTest(category_id=category_id), self.assertRaises(ValidationError):
                self.service.add_transaction(category_id, "100", "05.12.2026")

    def test_tc17_users_see_only_own_data(self):
        self.add("Продукты", "100", "05.12.2026")
        other = AuthService(self.db).register("other", "secret2", "secret2")
        other_service = TransactionService(self.db, other.id)
        self.assertEqual(other_service.search(TransactionFilter()), [])
        own_id = self.service.search(TransactionFilter())[0].id
        with self.assertRaises(ValidationError):
            other_service.delete_transaction(own_id)

    def test_tc18_categories(self):
        added = self.service.add_category("Кафе", "expense")
        self.assertIn("Кафе", [c.name for c in self.service.list_categories("expense")])
        with self.assertRaisesRegex(ValidationError, "уже есть"):
            self.service.add_category("Кафе", "expense")
        self.add("Продукты", "100", "05.12.2026")
        with self.assertRaisesRegex(ValidationError, "есть операции"):
            self.service.delete_category(self.cat["Продукты"])
        self.service.delete_category(added.id)
        self.assertNotIn("Кафе", [c.name for c in self.service.list_categories()])


class SearchIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = support.fresh_test_database()
        user = AuthService(self.db).register("student", "secret1", "secret1")
        self.service = TransactionService(self.db, user.id)
        cat = {c.name: c.id for c in self.service.list_categories()}
        data = [("Продукты", "500", "01.11.2026", "Пятёрочка"),
                ("Транспорт", "350", "15.11.2026", "такси домой"),
                ("Продукты", "1200", "03.12.2026", "Магнит"),
                ("Зарплата", "42000", "05.12.2026", "зарплата"),
                ("Транспорт", "60", "10.12.2026", "метро")]
        for name, amount, day, comment in data:
            self.service.add_transaction(cat[name], amount, day, comment)
        self.cat = cat

    def comments(self, **kwargs):
        return [t.comment for t in self.service.search(TransactionFilter(**kwargs))]

    def test_tc21_filter_by_period(self):
        self.assertEqual(self.comments(date_from=date(2026, 12, 1), date_to=date(2026, 12, 31)),
                         ["метро", "зарплата", "Магнит"])

    def test_tc21_filter_by_kind_category_amount_text(self):
        self.assertEqual(self.comments(kind="income"), ["зарплата"])
        self.assertEqual(self.comments(category_id=self.cat["Транспорт"]),
                         ["метро", "такси домой"])
        self.assertEqual(self.comments(min_cents=30_000, max_cents=60_000),
                         ["такси домой", "Пятёрочка"])
        self.assertEqual(self.comments(text="ТАКСИ"), ["такси домой"])
        self.assertEqual(self.comments(text="продукт"), ["Магнит", "Пятёрочка"])
        # Регистр кириллицы не важен (дефект встроенной LOWER() найден этим тестом).
        self.assertEqual(self.comments(text="мАГНИТ"), ["Магнит"])

    def test_tc21_combined_conditions_and_no_results(self):
        self.assertEqual(self.comments(kind="expense", min_cents=100_000), ["Магнит"])
        self.assertEqual(self.comments(kind="income", text="такси"), [])

    def test_tc23_sorting(self):
        self.assertEqual(self.comments(sort_by="amount", descending=False)[:2],
                         ["метро", "такси домой"])
        self.assertEqual(self.comments(sort_by="date", descending=False)[0], "Пятёрочка")


if __name__ == "__main__":
    unittest.main()
