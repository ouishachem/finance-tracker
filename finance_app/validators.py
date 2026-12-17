"""Проверка и преобразование пользовательского ввода (чистые функции без БД)."""

import re
from datetime import date, datetime

LOGIN_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,32}$")
MIN_PASSWORD_LENGTH = 6
MAX_AMOUNT_CENTS = 100_000_000_000  # 1 млрд рублей
MAX_COMMENT_LENGTH = 200
MAX_CATEGORY_LENGTH = 40

MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


class ValidationError(ValueError):
    """Ошибка пользовательского ввода с понятным сообщением на русском языке."""


def validate_login(login: str) -> str:
    """Проверяет логин и возвращает его без пробелов по краям."""
    login = (login or "").strip()
    if not login:
        raise ValidationError("Введите логин.")
    if not LOGIN_PATTERN.match(login):
        raise ValidationError(
            "Логин: от 3 до 32 символов, только латинские буквы, цифры и «_»."
        )
    return login


def validate_password(password: str) -> str:
    """Проверяет сложность пароля: длина и наличие букв и цифр."""
    password = password or ""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Пароль должен содержать не менее {MIN_PASSWORD_LENGTH} символов."
        )
    if not re.search(r"[A-Za-zА-Яа-яЁё]", password) or not re.search(r"\d", password):
        raise ValidationError("Пароль должен содержать хотя бы одну букву и одну цифру.")
    return password


def parse_amount(text: str) -> int:
    """Преобразует строку вида «1 234,50» в копейки (целое число)."""
    cleaned = (text or "").replace(" ", "").replace(" ", "").replace(",", ".")
    if not cleaned:
        raise ValidationError("Введите сумму.")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        raise ValidationError("Сумма должна быть положительным числом, например 1500 или 99,90.")
    rubles, _, kopecks = cleaned.partition(".")
    cents = int(rubles) * 100 + int(kopecks.ljust(2, "0") or 0)
    if cents <= 0:
        raise ValidationError("Сумма должна быть больше нуля.")
    if cents > MAX_AMOUNT_CENTS:
        raise ValidationError("Слишком большая сумма.")
    return cents


def parse_date(text: str) -> date:
    """Преобразует дату «ДД.ММ.ГГГГ» (или ISO «ГГГГ-ММ-ДД») в объект date."""
    text = (text or "").strip()
    if not text:
        raise ValidationError("Введите дату.")
    for pattern in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    raise ValidationError("Дата должна быть в формате ДД.ММ.ГГГГ, например 05.12.2026.")


def validate_comment(text: str) -> str:
    """Комментарий необязателен, но ограничен по длине."""
    text = (text or "").strip()
    if len(text) > MAX_COMMENT_LENGTH:
        raise ValidationError(f"Комментарий длиннее {MAX_COMMENT_LENGTH} символов.")
    return text


def validate_category_name(name: str) -> str:
    """Название категории: непустое и не длиннее лимита."""
    name = (name or "").strip()
    if not name:
        raise ValidationError("Введите название категории.")
    if len(name) > MAX_CATEGORY_LENGTH:
        raise ValidationError(f"Название категории длиннее {MAX_CATEGORY_LENGTH} символов.")
    return name


def format_amount(cents: int, with_currency: bool = True) -> str:
    """Форматирует копейки в строку «1 234,50 ₽»."""
    sign = "-" if cents < 0 else ""
    rubles, kopecks = divmod(abs(cents), 100)
    text = f"{sign}{rubles:,}".replace(",", " ") + f",{kopecks:02d}"
    return f"{text} ₽" if with_currency else text


def format_date(value: date | str) -> str:
    """Форматирует дату (date или ISO-строку) в «ДД.ММ.ГГГГ»."""
    if isinstance(value, str):
        value = date.fromisoformat(value)
    return value.strftime("%d.%m.%Y")


def month_key(value: date) -> str:
    """Ключ месяца «ГГГГ-ММ»."""
    return value.strftime("%Y-%m")


def month_title(key: str) -> str:
    """«2026-12» -> «Декабрь 2026»."""
    year, month = key.split("-")
    return f"{MONTH_NAMES[int(month) - 1]} {year}"


def shift_month(key: str, delta: int) -> str:
    """Сдвигает месяц «ГГГГ-ММ» на delta месяцев вперёд или назад."""
    year, month = map(int, key.split("-"))
    index = year * 12 + (month - 1) + delta
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def month_bounds(key: str) -> tuple[str, str]:
    """Первая и последняя даты месяца в ISO-формате."""
    first = date.fromisoformat(f"{key}-01")
    next_first = date.fromisoformat(f"{shift_month(key, 1)}-01")
    last = date.fromordinal(next_first.toordinal() - 1)
    return first.isoformat(), last.isoformat()
