"""Работа с базой данных SQLite: подключение и создание схемы."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT    NOT NULL,
    salt          TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS categories (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name    TEXT    NOT NULL,
    kind    TEXT    NOT NULL CHECK (kind IN ('income', 'expense')),
    UNIQUE (user_id, name, kind)
);

CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    op_date      TEXT    NOT NULL,
    comment      TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS budgets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    month       TEXT    NOT NULL,
    limit_cents INTEGER NOT NULL CHECK (limit_cents > 0),
    UNIQUE (user_id, category_id, month)
);

CREATE INDEX IF NOT EXISTS idx_transactions_user_date
    ON transactions (user_id, op_date);
"""


def _lower(value: str | None) -> str | None:
    return value.lower() if isinstance(value, str) else value


class Database:
    """Обёртка над файлом SQLite. Каждый вызов connection() — короткое соединение."""

    def __init__(self, path: Path | str):
        self.path = Path(path)

    def initialize(self) -> None:
        """Создаёт файл БД и таблицы, если их ещё нет."""
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript(SCHEMA_SQL)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Открывает соединение, фиксирует транзакцию при успехе и откатывает при ошибке."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        # Встроенная LOWER() в SQLite не переводит в нижний регистр кириллицу,
        # поэтому для поиска без учёта регистра регистрируем функцию на Python.
        conn.create_function("py_lower", 1, _lower, deterministic=True)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
