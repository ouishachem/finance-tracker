"""Корневое окно: переключение между экраном входа и главным окном."""

import tkinter as tk
from pathlib import Path

from . import APP_NAME
from .auth import AuthService, User
from .config import get_db_path
from .database import Database
from .ui.help_window import HelpWindow
from .ui.login_view import LoginView
from .ui.main_view import MainView
from .ui.theme import apply_theme


class FinanceApp(tk.Tk):
    def __init__(self, db_path: Path | str | None = None):
        super().__init__()
        self.db = Database(db_path or get_db_path())
        self.db.initialize()
        self.auth = AuthService(self.db)

        self.title(APP_NAME)
        self.geometry("1180x720")
        self.minsize(1050, 640)
        apply_theme(self)
        self.view: tk.Widget | None = None
        self.bind("<F1>", lambda _e: HelpWindow(self))
        self.show_login()

    def _switch(self, view: tk.Widget) -> None:
        if self.view is not None:
            self.view.destroy()
        self.view = view
        view.pack(fill="both", expand=True)

    def show_login(self) -> None:
        self._switch(LoginView(self, self.auth, on_success=self.show_main))

    def show_main(self, user: User) -> None:
        self._switch(MainView(self, self.db, user, on_logout=self.show_login))
