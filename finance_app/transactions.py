"""Фичи 1 и 2: управление операциями и категориями, поиск и фильтрация."""

import sqlite3
from dataclasses import dataclass
from datetime import date

from .database import Database
from .validators import (
    ValidationError, parse_amount, parse_date, validate_category_name, validate_comment,
)

KIND_TITLES = {"income": "Доход", "expense": "Расход"}

SORT_COLUMNS = {
    "date": "t.op_date", "amount": "t.amount_cents",
    "category": "c.name", "kind": "c.kind", "comment": "t.comment",
}


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    kind: str


@dataclass(frozen=True)
class Transaction:
    id: int
    category_id: int
    category_name: str
    kind: str
    amount_cents: int
    op_date: str
    comment: str

    @property
    def signed_cents(self) -> int:
        """Сумма со знаком: доходы положительные, расходы отрицательные."""
        return self.amount_cents if self.kind == "income" else -self.amount_cents


@dataclass
class TransactionFilter:
    """Условия поиска. Пустое поле означает «не учитывать»."""
    date_from: date | None = None
    date_to: date | None = None
    kind: str | None = None
    category_id: int | None = None
    min_cents: int | None = None
    max_cents: int | None = None
    text: str = ""
    sort_by: str = "date"
    descending: bool = True
    limit: int | None = None


def build_search_query(user_id: int, flt: TransactionFilter) -> tuple[str, list]:
    """Строит параметризованный SQL-запрос поиска операций (без конкатенации значений)."""
    if flt.date_from and flt.date_to and flt.date_from > flt.date_to:
        raise ValidationError("Дата «с» не может быть позже даты «по».")
    if flt.min_cents is not None and flt.max_cents is not None and flt.min_cents > flt.max_cents:
        raise ValidationError("Минимальная сумма больше максимальной.")
    if flt.sort_by not in SORT_COLUMNS:
        raise ValidationError("Неизвестное поле сортировки.")

    conditions = ["t.user_id = ?"]
    params: list = [user_id]
    if flt.date_from:
        conditions.append("t.op_date >= ?")
        params.append(flt.date_from.isoformat())
    if flt.date_to:
        conditions.append("t.op_date <= ?")
        params.append(flt.date_to.isoformat())
    if flt.kind:
        conditions.append("c.kind = ?")
        params.append(flt.kind)
    if flt.category_id:
        conditions.append("t.category_id = ?")
        params.append(flt.category_id)
    if flt.min_cents is not None:
        conditions.append("t.amount_cents >= ?")
        params.append(flt.min_cents)
    if flt.max_cents is not None:
        conditions.append("t.amount_cents <= ?")
        params.append(flt.max_cents)
    if flt.text.strip():
        conditions.append("(py_lower(t.comment) LIKE ? OR py_lower(c.name) LIKE ?)")
        pattern = f"%{flt.text.strip().lower()}%"
        params.extend([pattern, pattern])

    order = SORT_COLUMNS[flt.sort_by] + (" DESC" if flt.descending else " ASC")
    sql = (
        "SELECT t.id, t.category_id, c.name AS category_name, c.kind, "
        "t.amount_cents, t.op_date, t.comment "
        "FROM transactions t JOIN categories c ON c.id = t.category_id "
        f"WHERE {' AND '.join(conditions)} ORDER BY {order}, t.id DESC"
    )
    if flt.limit:
        sql += " LIMIT ?"
        params.append(flt.limit)
    return sql, params


def summarize(transactions: list[Transaction]) -> dict:
    """Итоги по списку операций: число, доходы, расходы, баланс (в копейках)."""
    income = sum(t.amount_cents for t in transactions if t.kind == "income")
    expense = sum(t.amount_cents for t in transactions if t.kind == "expense")
    return {"count": len(transactions), "income": income,
            "expense": expense, "balance": income - expense}


class TransactionService:
    """Операции и категории конкретного пользователя."""

    def __init__(self, db: Database, user_id: int):
        self.db = db
        self.user_id = user_id

    # ---------- категории ----------
    def list_categories(self, kind: str | None = None) -> list[Category]:
        sql = "SELECT id, name, kind FROM categories WHERE user_id = ?"
        params: list = [self.user_id]
        if kind:
            sql += " AND kind = ?"
            params.append(kind)
        sql += " ORDER BY kind DESC, name"
        with self.db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [Category(r["id"], r["name"], r["kind"]) for r in rows]

    def add_category(self, name: str, kind: str) -> Category:
        name = validate_category_name(name)
        if kind not in KIND_TITLES:
            raise ValidationError("Выберите тип категории.")
        try:
            with self.db.connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO categories (user_id, name, kind) VALUES (?, ?, ?)",
                    (self.user_id, name, kind),
                )
        except sqlite3.IntegrityError as error:
            raise ValidationError("Такая категория уже есть.") from error
        return Category(cursor.lastrowid, name, kind)

    def delete_category(self, category_id: int) -> None:
        try:
            with self.db.connection() as conn:
                conn.execute(
                    "DELETE FROM categories WHERE id = ? AND user_id = ?",
                    (category_id, self.user_id),
                )
        except sqlite3.IntegrityError as error:
            raise ValidationError(
                "Нельзя удалить категорию, по которой есть операции."
            ) from error

    def _check_category(self, conn: sqlite3.Connection, category_id: int | None) -> None:
        if not category_id:
            raise ValidationError("Выберите категорию.")
        row = conn.execute(
            "SELECT 1 FROM categories WHERE id = ? AND user_id = ?",
            (category_id, self.user_id),
        ).fetchone()
        if row is None:
            raise ValidationError("Категория не найдена.")

    # ---------- операции ----------
    def add_transaction(self, category_id: int | None, amount_text: str,
                        date_text: str, comment: str = "") -> int:
        cents = parse_amount(amount_text)
        op_date = parse_date(date_text)
        comment = validate_comment(comment)
        with self.db.connection() as conn:
            self._check_category(conn, category_id)
            cursor = conn.execute(
                "INSERT INTO transactions (user_id, category_id, amount_cents, op_date, comment) "
                "VALUES (?, ?, ?, ?, ?)",
                (self.user_id, category_id, cents, op_date.isoformat(), comment),
            )
        return cursor.lastrowid

    def update_transaction(self, transaction_id: int, category_id: int | None,
                           amount_text: str, date_text: str, comment: str = "") -> None:
        cents = parse_amount(amount_text)
        op_date = parse_date(date_text)
        comment = validate_comment(comment)
        with self.db.connection() as conn:
            self._check_category(conn, category_id)
            cursor = conn.execute(
                "UPDATE transactions SET category_id = ?, amount_cents = ?, op_date = ?, "
                "comment = ? WHERE id = ? AND user_id = ?",
                (category_id, cents, op_date.isoformat(), comment,
                 transaction_id, self.user_id),
            )
        if cursor.rowcount == 0:
            raise ValidationError("Операция не найдена.")

    def get_transaction(self, transaction_id: int) -> Transaction | None:
        found = [t for t in self.search(TransactionFilter()) if t.id == transaction_id]
        return found[0] if found else None

    def delete_transaction(self, transaction_id: int) -> Transaction:
        """Удаляет операцию и возвращает её копию, чтобы удаление можно было отменить."""
        deleted = self.get_transaction(transaction_id)
        if deleted is None:
            raise ValidationError("Операция не найдена.")
        with self.db.connection() as conn:
            conn.execute(
                "DELETE FROM transactions WHERE id = ? AND user_id = ?",
                (transaction_id, self.user_id),
            )
        return deleted

    def restore_transaction(self, transaction: Transaction) -> None:
        """Возвращает удалённую операцию с тем же идентификатором (отмена удаления)."""
        with self.db.connection() as conn:
            conn.execute(
                "INSERT INTO transactions "
                "(id, user_id, category_id, amount_cents, op_date, comment) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (transaction.id, self.user_id, transaction.category_id,
                 transaction.amount_cents, transaction.op_date, transaction.comment),
            )

    def search(self, flt: TransactionFilter) -> list[Transaction]:
        sql, params = build_search_query(self.user_id, flt)
        with self.db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [Transaction(r["id"], r["category_id"], r["category_name"], r["kind"],
                            r["amount_cents"], r["op_date"], r["comment"]) for r in rows]

    def balance(self) -> int:
        """Общий баланс пользователя за всё время (в копейках)."""
        return summarize(self.search(TransactionFilter()))["balance"]
