"""Экран входа и регистрации."""

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from .. import APP_NAME
from ..auth import AuthError, AuthService, User
from ..validators import MIN_PASSWORD_LENGTH


class LoginView(ttk.Frame):
    """Карточка с двумя режимами: «Вход» и «Регистрация»."""

    def __init__(self, master: tk.Misc, auth: AuthService, on_success: Callable[[User], None]):
        super().__init__(master, padding=20)
        self.auth = auth
        self.on_success = on_success
        self.mode = "login"

        self.login_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.show_password_var = tk.BooleanVar(value=False)

        card = ttk.Frame(self, style="Card.TFrame", padding=(36, 28))
        card.place(relx=0.5, rely=0.45, anchor="center")
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text=APP_NAME, style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.subtitle = ttk.Label(card, style="CardMuted.TLabel")
        self.subtitle.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 18))

        ttk.Label(card, text="Логин", style="Card.TLabel").grid(row=2, column=0, sticky="w")
        self.login_entry = ttk.Entry(card, textvariable=self.login_var, width=32)
        self.login_entry.grid(row=3, column=0, columnspan=2, sticky="we", pady=(2, 10))

        ttk.Label(card, text="Пароль", style="Card.TLabel").grid(row=4, column=0, sticky="w")
        self.password_entry = ttk.Entry(card, textvariable=self.password_var, show="•")
        self.password_entry.grid(row=5, column=0, columnspan=2, sticky="we", pady=(2, 10))

        self.confirm_label = ttk.Label(card, text="Повторите пароль", style="Card.TLabel")
        self.confirm_entry = ttk.Entry(card, textvariable=self.confirm_var, show="•")
        self.rules_label = ttk.Label(
            card, style="CardMuted.TLabel", justify="left",
            text=(f"Логин: 3–32 символа (латиница, цифры, «_»).\n"
                  f"Пароль: от {MIN_PASSWORD_LENGTH} символов, буквы и цифры."))

        self.show_check = ttk.Checkbutton(
            card, text="Показать пароль", style="Card.TCheckbutton",
            variable=self.show_password_var, command=self._toggle_password)
        self.show_check.grid(row=9, column=0, columnspan=2, sticky="w")

        self.error_label = ttk.Label(card, style="CardError.TLabel", wraplength=300)
        self.error_label.grid(row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))

        self.submit_button = ttk.Button(card, style="Primary.TButton", command=self.submit)
        self.submit_button.grid(row=11, column=0, columnspan=2, sticky="we", pady=(12, 6))

        self.switch_button = ttk.Button(card, style="Link.TButton", command=self.toggle_mode)
        self.switch_button.grid(row=12, column=0, columnspan=2)

        self.card = card
        self.bind_all("<Return>", self._on_enter)
        self._apply_mode()
        self.login_entry.focus_set()

    def destroy(self) -> None:
        self.unbind_all("<Return>")
        super().destroy()

    def _on_enter(self, _event: tk.Event) -> None:
        self.submit()

    def _toggle_password(self) -> None:
        mask = "" if self.show_password_var.get() else "•"
        self.password_entry.configure(show=mask)
        self.confirm_entry.configure(show=mask)

    def toggle_mode(self) -> None:
        self.mode = "register" if self.mode == "login" else "login"
        self._apply_mode()

    def _apply_mode(self) -> None:
        """Перестраивает карточку под выбранный режим."""
        self.error_label.configure(text="")
        if self.mode == "login":
            self.subtitle.configure(text="Вход в учётную запись")
            self.submit_button.configure(text="Войти")
            self.switch_button.configure(text="Нет аккаунта? Зарегистрироваться")
            for widget in (self.confirm_label, self.confirm_entry, self.rules_label):
                widget.grid_remove()
        else:
            self.subtitle.configure(text="Создание новой учётной записи")
            self.submit_button.configure(text="Зарегистрироваться")
            self.switch_button.configure(text="Уже есть аккаунт? Войти")
            self.confirm_label.grid(row=6, column=0, sticky="w")
            self.confirm_entry.grid(row=7, column=0, columnspan=2, sticky="we", pady=(2, 10))
            self.rules_label.grid(row=8, column=0, columnspan=2, sticky="w", pady=(0, 8))

    def submit(self) -> None:
        """Отправляет форму; при ошибке показывает понятное сообщение под полями."""
        try:
            if self.mode == "login":
                user = self.auth.login(self.login_var.get(), self.password_var.get())
            else:
                user = self.auth.register(self.login_var.get(), self.password_var.get(),
                                          self.confirm_var.get())
        except AuthError as error:
            self.error_label.configure(text=str(error))
            return
        self.on_success(user)
