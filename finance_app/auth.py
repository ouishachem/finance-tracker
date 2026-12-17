"""Регистрация и авторизация пользователей."""

import hashlib
import hmac
import secrets
import sqlite3
from dataclasses import dataclass

from .database import Database
from .validators import ValidationError, validate_login, validate_password

PBKDF2_ITERATIONS = 120_000

DEFAULT_CATEGORIES = {
    "expense": ["Продукты", "Транспорт", "Жильё", "Связь и интернет",
                "Здоровье", "Развлечения", "Одежда", "Прочие расходы"],
    "income": ["Зарплата", "Стипендия", "Подработка", "Подарки", "Прочие доходы"],
}


class AuthError(Exception):
    """Ошибка регистрации или входа (сообщение показывается пользователю)."""


@dataclass(frozen=True)
class User:
    id: int
    login: str


def hash_password(password: str, salt: str) -> str:
    """Хэширует пароль алгоритмом PBKDF2-HMAC-SHA256 с солью."""
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS
    )
    return digest.hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Сравнивает пароль с сохранённым хэшем за постоянное время."""
    return hmac.compare_digest(hash_password(password, salt), expected_hash)


class AuthService:
    """Бизнес-логика регистрации и входа."""

    def __init__(self, db: Database):
        self.db = db

    def register(self, login: str, password: str, password_confirm: str) -> User:
        """Создаёт нового пользователя и набор стандартных категорий."""
        try:
            login = validate_login(login)
            validate_password(password)
        except ValidationError as error:
            raise AuthError(str(error)) from error
        if password != password_confirm:
            raise AuthError("Пароли не совпадают.")

        salt = secrets.token_hex(16)
        try:
            with self.db.connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO users (login, password_hash, salt) VALUES (?, ?, ?)",
                    (login, hash_password(password, salt), salt),
                )
                user_id = cursor.lastrowid
                conn.executemany(
                    "INSERT INTO categories (user_id, name, kind) VALUES (?, ?, ?)",
                    [(user_id, name, kind)
                     for kind, names in DEFAULT_CATEGORIES.items() for name in names],
                )
        except sqlite3.IntegrityError as error:
            raise AuthError("Пользователь с таким логином уже существует.") from error
        return User(user_id, login)

    def login(self, login: str, password: str) -> User:
        """Проверяет логин и пароль, возвращает пользователя."""
        login = (login or "").strip()
        if not login or not password:
            raise AuthError("Введите логин и пароль.")
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT id, login, password_hash, salt FROM users WHERE login = ?",
                (login,),
            ).fetchone()
        # Одинаковое сообщение не подсказывает, существует ли логин.
        if row is None or not verify_password(password, row["salt"], row["password_hash"]):
            raise AuthError("Неверный логин или пароль.")
        return User(row["id"], row["login"])
