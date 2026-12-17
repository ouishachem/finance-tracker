"""Общие виджеты и вспомогательные функции интерфейса."""

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from . import theme


class StatusBar(ttk.Label):
    """Строка состояния внизу окна: показывает результат последнего действия."""

    def __init__(self, master: tk.Misc):
        super().__init__(master, style="Status.TLabel", anchor="w")
        self.show("Готово")

    def show(self, message: str) -> None:
        self.configure(text=f"{datetime.now():%H:%M:%S}  ·  {message}")


def make_tree(master: tk.Misc, columns: list[tuple[str, str, int, str]],
              height: int = 12, stretch_column: str = "comment") -> ttk.Treeview:
    """Создаёт таблицу с вертикальной прокруткой.

    columns: (идентификатор, заголовок, ширина, выравнивание "w"/"e"/"center").
    """
    frame = ttk.Frame(master)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                        height=height, selectmode="browse")
    for key, title, width, anchor in columns:
        tree.heading(key, text=title, anchor=anchor)
        tree.column(key, width=width, anchor=anchor, stretch=(key == stretch_column))
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    tree.tag_configure("income", foreground=theme.INCOME)
    tree.tag_configure("expense", foreground=theme.EXPENSE)
    tree.tag_configure("over", foreground=theme.EXPENSE)
    tree.tag_configure("warning", foreground=theme.WARNING)
    tree.tag_configure("ok", foreground=theme.INCOME)
    tree.container = frame  # type: ignore[attr-defined]
    return tree


def labeled_entry(master: tk.Misc, row: int, label: str, variable: tk.StringVar,
                  hint: str = "", width: int = 22, on_card: bool = False,
                  show: str = "") -> ttk.Entry:
    """Строка формы «подпись — поле — подсказка»."""
    ttk.Label(master, text=label, style="Card.TLabel" if on_card else "TLabel").grid(
        row=row, column=0, sticky="w", pady=4, padx=(0, 8))
    entry = ttk.Entry(master, textvariable=variable, width=width, show=show)
    entry.grid(row=row, column=1, sticky="we", pady=4)
    if hint:
        ttk.Label(master, text=hint, style="CardMuted.TLabel" if on_card else "Muted.TLabel"
                  ).grid(row=row, column=2, sticky="w", padx=(8, 0))
    return entry
