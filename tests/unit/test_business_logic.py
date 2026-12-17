"""Модульные тесты бизнес-логики поиска и аналитики (TC-19–TC-26)."""

import unittest
from datetime import date

import support  # noqa: F401
from finance_app.analytics import budget_state, group_by_category
from finance_app.transactions import (
    Transaction, TransactionFilter, build_search_query, summarize,
)
from finance_app.validators import ValidationError


def tx(id_, kind, category_id, name, cents, op_date="2026-12-01", comment=""):
    return Transaction(id_, category_id, name, kind, cents, op_date, comment)


SAMPLE = [
    tx(1, "income", 10, "Зарплата", 4_000_000),
    tx(2, "expense", 1, "Продукты", 150_000),
    tx(3, "expense", 1, "Продукты", 50_000),
    tx(4, "expense", 2, "Транспорт", 100_000),
    tx(5, "income", 11, "Стипендия", 300_000),
]


class SearchQueryTests(unittest.TestCase):
    def test_tc19_empty_filter_only_user_condition(self):
        sql, params = build_search_query(5, TransactionFilter())
        self.assertIn("WHERE t.user_id = ? ORDER BY t.op_date DESC", sql)
        self.assertEqual(params, [5])

    def test_tc19_all_conditions_are_parameters(self):
        flt = TransactionFilter(date_from=date(2026, 12, 1), date_to=date(2026, 12, 31),
                                kind="expense", category_id=3, min_cents=100,
                                max_cents=5000, text="  Такси ", sort_by="amount",
                                descending=False, limit=50)
        sql, params = build_search_query(1, flt)
        self.assertEqual(sql.count("?"), len(params))
        self.assertEqual(params, [1, "2026-12-01", "2026-12-31", "expense", 3, 100, 5000,
                                  "%такси%", "%такси%", 50])
        self.assertIn("ORDER BY t.amount_cents ASC", sql)
        self.assertNotIn("такси", sql.lower())  # значение не подставлено в текст запроса

    def test_tc20_inconsistent_filters_rejected(self):
        bad_filters = [
            TransactionFilter(date_from=date(2026, 12, 31), date_to=date(2026, 12, 1)),
            TransactionFilter(min_cents=500, max_cents=100),
            TransactionFilter(sort_by="password_hash"),
        ]
        for flt in bad_filters:
            with self.subTest(flt=flt), self.assertRaises(ValidationError):
                build_search_query(1, flt)


class SummaryTests(unittest.TestCase):
    def test_tc22_summarize(self):
        self.assertEqual(summarize(SAMPLE), {"count": 5, "income": 4_300_000,
                                             "expense": 300_000, "balance": 4_000_000})
        self.assertEqual(summarize([]), {"count": 0, "income": 0, "expense": 0, "balance": 0})

    def test_tc22_signed_amount(self):
        self.assertEqual(SAMPLE[0].signed_cents, 4_000_000)
        self.assertEqual(SAMPLE[1].signed_cents, -150_000)


class GroupingTests(unittest.TestCase):
    def test_tc25_expenses_grouped_and_sorted(self):
        groups = group_by_category(SAMPLE, "expense")
        self.assertEqual([(g.name, g.total_cents) for g in groups],
                         [("Продукты", 200_000), ("Транспорт", 100_000)])
        self.assertEqual([g.share_percent for g in groups], [66.7, 33.3])

    def test_tc25_no_data(self):
        self.assertEqual(group_by_category([], "expense"), [])


class BudgetStateTests(unittest.TestCase):
    def test_tc26_states(self):
        self.assertEqual(budget_state(10_000, 5_000), (50.0, "ok"))
        self.assertEqual(budget_state(10_000, 8_000), (80.0, "warning"))
        self.assertEqual(budget_state(10_000, 10_000), (100.0, "warning"))
        self.assertEqual(budget_state(10_000, 10_001), (100.0, "over"))
        self.assertEqual(budget_state(10_000, 0), (0.0, "ok"))

    def test_tc26_invalid_limit(self):
        with self.assertRaises(ValidationError):
            budget_state(0, 100)


if __name__ == "__main__":
    unittest.main()
