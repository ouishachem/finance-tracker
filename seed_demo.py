"""Заполняет основную БД демонстрационными данными.

Создаёт пользователя demo / demo123 с операциями за последние три месяца.
Запуск: python seed_demo.py
"""

import random
from datetime import date, timedelta

from finance_app.analytics import AnalyticsService
from finance_app.auth import AuthError, AuthService
from finance_app.config import get_db_path
from finance_app.database import Database
from finance_app.transactions import TransactionService
from finance_app.validators import format_date, month_key

DEMO_LOGIN = "demo"
DEMO_PASSWORD = "demo123"

EXPENSES = [  # категория, минимум, максимум (руб.), раз в месяц, комментарии
    ("Продукты", 300, 2500, 9, ["Пятёрочка", "Магнит", "ВкусВилл", "рынок"]),
    ("Транспорт", 60, 600, 6, ["метро", "такси", "пополнение Подорожника"]),
    ("Жильё", 18000, 18000, 1, ["аренда комнаты"]),
    ("Связь и интернет", 450, 650, 1, ["мобильная связь"]),
    ("Развлечения", 400, 2200, 3, ["кино", "кафе с друзьями", "концерт"]),
    ("Здоровье", 300, 1500, 1, ["аптека"]),
    ("Одежда", 1500, 4500, 1, ["куртка", "кроссовки", "свитер"]),
]
INCOMES = [("Зарплата", 42000, 42000, ["зарплата за месяц"]),
           ("Стипендия", 3200, 3200, ["академическая стипендия"]),
           ("Подработка", 3000, 8000, ["фриланс-заказ"])]


def seed(db_path=None) -> None:
    db = Database(db_path or get_db_path())
    db.initialize()
    try:
        user = AuthService(db).register(DEMO_LOGIN, DEMO_PASSWORD, DEMO_PASSWORD)
    except AuthError:
        print("Пользователь demo уже существует — данные не изменены.")
        return
    service = TransactionService(db, user.id)
    categories = {c.name: c.id for c in service.list_categories()}
    rng = random.Random(42)
    today = date.today()
    first_month = date(today.year, today.month, 1) - timedelta(days=62)
    start = date(first_month.year, first_month.month, 1)
    day = start
    while day <= today:
        if day.day == 5:
            for name, low, high, comments in INCOMES:
                if name != "Подработка" or rng.random() < 0.6:
                    service.add_transaction(categories[name], str(rng.randint(low, high)),
                                            format_date(day), rng.choice(comments))
        for name, low, high, per_month, comments in EXPENSES:
            if name in ("Жильё", "Связь и интернет") and day.day != 3:
                continue
            if name not in ("Жильё", "Связь и интернет") and rng.random() > per_month / 30:
                continue
            amount = rng.randint(low, high) + (rng.choice([0, 0, 0.5, 0.9]) if low != high else 0)
            service.add_transaction(categories[name], f"{amount:.2f}".replace(".", ","),
                                    format_date(day), rng.choice(comments))
        day += timedelta(days=1)
    analytics = AnalyticsService(db, user.id)
    month = month_key(today)
    spent = {c.name: c.total_cents
             for c in analytics.month_summary(month).expense_by_category}
    # Лимиты подобраны так, чтобы показать все три статуса бюджета.
    limits = {
        "Продукты": max(spent.get("Продукты", 0) * 2, 1_000_000),           # в норме
        "Транспорт": max(spent.get("Транспорт", 0) * 100 // 88, 100_000),  # почти исчерпан
        "Развлечения": max(spent.get("Развлечения", 0) * 2 // 3, 100_000),  # превышен
    }
    for name, cents in limits.items():
        rubles = -(-cents // 10_000) * 100  # округление вверх до сотен рублей
        analytics.set_budget(categories[name], month, str(rubles))
    print(f"Готово: пользователь {DEMO_LOGIN} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    seed()
