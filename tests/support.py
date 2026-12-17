"""Общие средства для тестов: изолированная тестовая база данных."""

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from finance_app.config import DATA_DIR, DB_PATH_ENV, MAIN_DB_PATH  # noqa: E402
from finance_app.database import Database  # noqa: E402

# Отдельная БД только для прогона тестов. Основная finance.db не затрагивается.
TEST_DB_PATH = DATA_DIR / "finance_test.db"
assert TEST_DB_PATH != MAIN_DB_PATH


def fresh_test_database() -> Database:
    """Пересоздаёт пустую тестовую БД со схемой и возвращает её."""
    TEST_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    os.environ[DB_PATH_ENV] = str(TEST_DB_PATH)
    db = Database(TEST_DB_PATH)
    db.initialize()
    return db
