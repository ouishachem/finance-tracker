"""Интеграционные тесты статистики, бюджетов и экспорта с тестовой БД (TC-27–TC-29)."""

import csv
import tempfile
import unittest
from pathlib import Path

import support
from finance_app.analytics import AnalyticsService
from finance_app.auth import AuthService
from finance_app.transactions import TransactionService
from finance_app.validators import ValidationError


class AnalyticsIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.db = support.fresh_test_database()
        user = AuthService(self.db).register("student", "secret1", "secret1")
        tx = TransactionService(self.db, user.id)
        self.cat = {c.name: c.id for c in tx.list_categories()}
        for name, amount, day in [("Зарплата", "40000", "05.12.2026"),
                                  ("Продукты", "3000", "06.12.2026"),
                                  ("Продукты", "1000,50", "20.12.2026"),
                                  ("Транспорт", "1000", "07.12.2026"),
                                  ("Продукты", "777", "30.11.2026")]:
            tx.add_transaction(self.cat[name], amount, day, "тест")
        self.analytics = AnalyticsService(self.db, user.id)

    def test_tc27_month_summary(self):
        summary = self.analytics.month_summary("2026-12")
        self.assertEqual((summary.income_cents, summary.expense_cents, summary.balance_cents,
                          summary.count), (4_000_000, 500_050, 3_499_950, 4))
        self.assertEqual([(c.name, c.total_cents) for c in summary.expense_by_category],
                         [("Продукты", 400_050), ("Транспорт", 100_000)])
        self.assertEqual(self.analytics.month_summary("2026-11").expense_cents, 77_700)

    def test_tc28_budget_set_update_and_status(self):
        self.analytics.set_budget(self.cat["Продукты"], "2026-12", "5000")
        self.analytics.set_budget(self.cat["Транспорт"], "2026-12", "900")
        self.analytics.set_budget(self.cat["Продукты"], "2026-12", "4500")  # обновление
        statuses = {s.category_name: s for s in self.analytics.budget_statuses("2026-12")}
        self.assertEqual(statuses["Продукты"].limit_cents, 450_000)
        self.assertEqual(statuses["Продукты"].state, "warning")
        self.assertEqual(statuses["Транспорт"].state, "over")
        self.assertEqual(statuses["Транспорт"].remaining_cents, -10_000)
        self.assertEqual(self.analytics.budget_statuses("2027-01"), [])

    def test_tc28_budget_only_for_expense(self):
        with self.assertRaises(ValidationError):
            self.analytics.set_budget(self.cat["Зарплата"], "2026-12", "1000")
        with self.assertRaises(ValidationError):
            self.analytics.set_budget(None, "2026-12", "1000")

    def test_tc28_delete_budget(self):
        self.analytics.set_budget(self.cat["Продукты"], "2026-12", "5000")
        budget = self.analytics.budget_statuses("2026-12")[0]
        self.analytics.delete_budget(budget.budget_id)
        self.assertEqual(self.analytics.budget_statuses("2026-12"), [])

    def test_tc29_export_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.analytics.export_month_report("2026-12", Path(folder) / "report.csv")
            with path.open(encoding="utf-8-sig") as file:
                rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(rows[0], ["Отчёт за Декабрь 2026"])
        self.assertIn(["Расходы", "5 000,50"], rows)
        self.assertIn(["Продукты", "4 000,50", "80,0"], rows)
        self.assertEqual(sum(1 for r in rows if r and r[-1] == "тест"), 4)


if __name__ == "__main__":
    unittest.main()
