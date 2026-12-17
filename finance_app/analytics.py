"""Фича 3: статистика за месяц, бюджеты (лимиты расходов) и экспорт отчёта."""

import csv
from dataclasses import dataclass
from pathlib import Path

from .database import Database
from .transactions import KIND_TITLES, Transaction, TransactionFilter, TransactionService, summarize
from .validators import (
    ValidationError, format_amount, format_date, month_bounds, month_title, parse_amount,
    parse_date,
)

WARNING_PERCENT = 80  # с этого процента бюджет считается «почти исчерпан»


@dataclass(frozen=True)
class CategoryTotal:
    category_id: int
    name: str
    kind: str
    total_cents: int
    share_percent: float


@dataclass(frozen=True)
class MonthSummary:
    month: str
    income_cents: int
    expense_cents: int
    balance_cents: int
    count: int
    expense_by_category: list[CategoryTotal]
    income_by_category: list[CategoryTotal]


@dataclass(frozen=True)
class BudgetStatus:
    budget_id: int
    category_id: int
    category_name: str
    limit_cents: int
    spent_cents: int
    percent: float
    state: str  # "ok", "warning", "over"

    @property
    def remaining_cents(self) -> int:
        return self.limit_cents - self.spent_cents


def group_by_category(transactions: list[Transaction], kind: str) -> list[CategoryTotal]:
    """Суммы по категориям одного типа, по убыванию, с долей в процентах."""
    totals: dict[int, list] = {}
    for t in transactions:
        if t.kind != kind:
            continue
        entry = totals.setdefault(t.category_id, [t.category_name, 0])
        entry[1] += t.amount_cents
    grand_total = sum(value for _, value in totals.values())
    result = [
        CategoryTotal(cid, name, kind, value,
                      round(value * 100 / grand_total, 1) if grand_total else 0.0)
        for cid, (name, value) in totals.items()
    ]
    return sorted(result, key=lambda c: (-c.total_cents, c.name))


def budget_state(limit_cents: int, spent_cents: int) -> tuple[float, str]:
    """Процент использования бюджета и его состояние."""
    if limit_cents <= 0:
        raise ValidationError("Лимит бюджета должен быть больше нуля.")
    percent = round(spent_cents * 100 / limit_cents, 1)
    if spent_cents > limit_cents:
        return percent, "over"
    if percent >= WARNING_PERCENT:
        return percent, "warning"
    return percent, "ok"


class AnalyticsService:
    """Статистика и бюджеты пользователя."""

    def __init__(self, db: Database, user_id: int):
        self.db = db
        self.user_id = user_id
        self.transactions = TransactionService(db, user_id)

    def month_transactions(self, month: str) -> list[Transaction]:
        first, last = month_bounds(month)
        return self.transactions.search(TransactionFilter(
            date_from=parse_date(first), date_to=parse_date(last),
            sort_by="date", descending=False,
        ))

    def month_summary(self, month: str) -> MonthSummary:
        items = self.month_transactions(month)
        totals = summarize(items)
        return MonthSummary(
            month=month, income_cents=totals["income"], expense_cents=totals["expense"],
            balance_cents=totals["balance"], count=totals["count"],
            expense_by_category=group_by_category(items, "expense"),
            income_by_category=group_by_category(items, "income"),
        )

    # ---------- бюджеты ----------
    def set_budget(self, category_id: int | None, month: str, limit_text: str) -> None:
        """Создаёт или обновляет лимит расходов по категории на месяц."""
        if not category_id:
            raise ValidationError("Выберите категорию расходов.")
        limit_cents = parse_amount(limit_text)
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT kind FROM categories WHERE id = ? AND user_id = ?",
                (category_id, self.user_id),
            ).fetchone()
            if row is None or row["kind"] != "expense":
                raise ValidationError("Бюджет можно задать только для категории расходов.")
            conn.execute(
                "INSERT INTO budgets (user_id, category_id, month, limit_cents) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (user_id, category_id, month) "
                "DO UPDATE SET limit_cents = excluded.limit_cents",
                (self.user_id, category_id, month, limit_cents),
            )

    def delete_budget(self, budget_id: int) -> None:
        with self.db.connection() as conn:
            conn.execute("DELETE FROM budgets WHERE id = ? AND user_id = ?",
                         (budget_id, self.user_id))

    def budget_statuses(self, month: str) -> list[BudgetStatus]:
        spent = {c.category_id: c.total_cents
                 for c in self.month_summary(month).expense_by_category}
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT b.id, b.category_id, c.name, b.limit_cents FROM budgets b "
                "JOIN categories c ON c.id = b.category_id "
                "WHERE b.user_id = ? AND b.month = ? ORDER BY c.name",
                (self.user_id, month),
            ).fetchall()
        result = []
        for r in rows:
            used = spent.get(r["category_id"], 0)
            percent, state = budget_state(r["limit_cents"], used)
            result.append(BudgetStatus(r["id"], r["category_id"], r["name"],
                                       r["limit_cents"], used, percent, state))
        return result

    # ---------- экспорт ----------
    def export_month_report(self, month: str, path: Path | str) -> Path:
        """Сохраняет отчёт за месяц в CSV (разделитель «;», открывается в Excel)."""
        path = Path(path)
        summary = self.month_summary(month)
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow([f"Отчёт за {month_title(month)}"])
            writer.writerow(["Доходы", format_amount(summary.income_cents, False)])
            writer.writerow(["Расходы", format_amount(summary.expense_cents, False)])
            writer.writerow(["Баланс", format_amount(summary.balance_cents, False)])
            writer.writerow([])
            writer.writerow(["Расходы по категориям", "Сумма, ₽", "Доля, %"])
            for item in summary.expense_by_category:
                writer.writerow([item.name, format_amount(item.total_cents, False),
                                 str(item.share_percent).replace(".", ",")])
            writer.writerow([])
            writer.writerow(["Дата", "Тип", "Категория", "Сумма, ₽", "Комментарий"])
            for t in self.month_transactions(month):
                writer.writerow([format_date(t.op_date), KIND_TITLES[t.kind], t.category_name,
                                 format_amount(t.amount_cents, False), t.comment])
        return path
