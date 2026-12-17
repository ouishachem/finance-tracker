"""Настройки приложения: пути к файлам базы данных."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Основная база данных приложения.
MAIN_DB_PATH = DATA_DIR / "finance.db"

# Переменная окружения позволяет подменить БД (например, тестовой).
DB_PATH_ENV = "FINANCE_DB_PATH"


def get_db_path() -> Path:
    """Возвращает путь к файлу БД с учётом переменной окружения."""
    return Path(os.environ.get(DB_PATH_ENV, str(MAIN_DB_PATH)))
