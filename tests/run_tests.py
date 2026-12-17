"""Запуск всех тестов из консоли.

    python tests/run_tests.py              # все тесты
    python tests/run_tests.py unit         # только модульные
    python tests/run_tests.py integration  # только интеграционные (с тестовой БД)
    python tests/run_tests.py ui           # только тесты интерфейса
"""

import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SUITES = ("unit", "integration", "ui")


def main() -> int:
    sys.path.insert(0, str(TESTS_DIR.parent))
    sys.path.insert(0, str(TESTS_DIR))
    selected = sys.argv[1:] or list(SUITES)
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for name in selected:
        if name not in SUITES:
            print(f"Неизвестный набор тестов: {name}. Доступно: {', '.join(SUITES)}")
            return 2
        suite.addTests(loader.discover(str(TESTS_DIR / name), top_level_dir=str(TESTS_DIR)))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
