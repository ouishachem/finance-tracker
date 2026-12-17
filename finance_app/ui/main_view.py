"""Главное окно после входа: шапка, три вкладки-фичи и строка состояния."""

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from .. import APP_NAME
from ..analytics import AnalyticsService
from ..auth import User
from ..database import Database
from ..transactions import TransactionService
from ..validators import format_amount
from .help_window import HelpWindow
from .operations_tab import OperationsTab
from .search_tab import SearchTab
from .stats_tab import StatsTab
from .widgets import StatusBar


class MainView(ttk.Frame):
    def __init__(self, master: tk.Misc, db: Database, user: User,
                 on_logout: Callable[[], None]):
        super().__init__(master)
        self.user = user
        self.on_logout = on_logout
        self.transactions = TransactionService(db, user.id)
        self.analytics = AnalyticsService(db, user.id)

        self._build_header()
        self.status_bar = StatusBar(self)
        self.status_bar.pack(side="bottom", fill="x")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(10, 6))
        self.operations_tab = OperationsTab(self.notebook, self.transactions,
                                            self.data_changed, self.set_status)
        self.search_tab = SearchTab(self.notebook, self.transactions, self.set_status)
        self.stats_tab = StatsTab(self.notebook, self.analytics, self.transactions,
                                  self.set_status)
        self.notebook.add(self.operations_tab, text="  Операции  ")
        self.notebook.add(self.search_tab, text="  Поиск  ")
        self.notebook.add(self.stats_tab, text="  Статистика  ")

        self.update_balance()
        self.set_status(f"Добро пожаловать, {user.login}! Нажмите F1, чтобы открыть справку")

    def _build_header(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        header.pack(side="top", fill="x")
        ttk.Label(header, text=APP_NAME, style="HeaderTitle.TLabel").pack(side="left")
        ttk.Button(header, text="Выйти", style="Header.TButton",
                   command=self.logout).pack(side="right")
        ttk.Button(header, text="Справка (F1)", style="Header.TButton",
                   command=self.show_help).pack(side="right", padx=8)
        self.balance_label = ttk.Label(header, style="HeaderValue.TLabel")
        self.balance_label.pack(side="right", padx=(4, 16))
        ttk.Label(header, text="Общий баланс:", style="Header.TLabel").pack(side="right")
        ttk.Label(header, text=f"Пользователь: {self.user.login}",
                  style="Header.TLabel").pack(side="right", padx=16)

    def set_status(self, message: str) -> None:
        self.status_bar.show(message)

    def update_balance(self) -> None:
        self.balance_label.configure(text=format_amount(self.transactions.balance()))

    def data_changed(self) -> None:
        """Вызывается после любого изменения данных: обновляет все вкладки."""
        self.operations_tab.refresh()
        self.search_tab.reload_categories()
        self.search_tab.search()
        self.stats_tab.refresh()
        self.update_balance()

    def show_help(self) -> None:
        HelpWindow(self)

    def logout(self) -> None:
        if messagebox.askyesno("Выход", "Выйти из учётной записи?", parent=self):
            self.on_logout()
