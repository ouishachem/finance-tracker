"""Вкладка «Поиск» — фича 2: поиск и фильтрация операций по нескольким условиям."""

import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import ttk

from ..transactions import KIND_TITLES, TransactionFilter, TransactionService, summarize
from ..validators import (
    ValidationError, format_amount, format_date, month_bounds, month_key, parse_amount,
    parse_date, shift_month,
)
from .widgets import make_tree

ALL = "Все"
KIND_BY_TITLE = {ALL: None, "Доход": "income", "Расход": "expense"}
COLUMN_TITLES = {"date": "Дата", "kind": "Тип", "category": "Категория",
                 "amount": "Сумма", "comment": "Комментарий"}


class SearchTab(ttk.Frame):
    def __init__(self, master: tk.Misc, service: TransactionService,
                 set_status: Callable[[str], None]):
        super().__init__(master, padding=12)
        self.service = service
        self.set_status = set_status
        self.sort_by = "date"
        self.descending = True
        self.categories: dict[str, int] = {}

        self.date_from_var = tk.StringVar()
        self.date_to_var = tk.StringVar()
        self.kind_var = tk.StringVar(value=ALL)
        self.category_var = tk.StringVar(value=ALL)
        self.min_var = tk.StringVar()
        self.max_var = tk.StringVar()
        self.text_var = tk.StringVar()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_filters()
        self._build_results()
        self.reload_categories()
        self.set_period("month")

    def _build_filters(self) -> None:
        box = ttk.LabelFrame(self, text="Условия поиска", padding=12)
        box.grid(row=0, column=0, sticky="we")

        ttk.Label(box, text="Период с").grid(row=0, column=0, sticky="w")
        ttk.Entry(box, textvariable=self.date_from_var, width=12).grid(row=0, column=1, padx=4)
        ttk.Label(box, text="по").grid(row=0, column=2)
        ttk.Entry(box, textvariable=self.date_to_var, width=12).grid(row=0, column=3, padx=4)
        quick = ttk.Frame(box)
        quick.grid(row=0, column=4, columnspan=4, sticky="w", padx=(8, 0))
        for key, title in (("month", "Этот месяц"), ("prev", "Прошлый месяц"),
                           ("year", "Этот год"), ("all", "Всё время")):
            ttk.Button(quick, text=title, command=lambda k=key: self.set_period(k, True)
                       ).pack(side="left", padx=(0, 4))

        ttk.Label(box, text="Тип").grid(row=1, column=0, sticky="w", pady=(10, 0))
        kind_box = ttk.Combobox(box, textvariable=self.kind_var, state="readonly", width=10,
                                values=list(KIND_BY_TITLE))
        kind_box.grid(row=1, column=1, sticky="w", padx=4, pady=(10, 0))
        kind_box.bind("<<ComboboxSelected>>", lambda _e: self.reload_categories())
        ttk.Label(box, text="Категория").grid(row=1, column=2, sticky="w", pady=(10, 0))
        self.category_box = ttk.Combobox(box, textvariable=self.category_var,
                                         state="readonly", width=20)
        self.category_box.grid(row=1, column=3, columnspan=2, sticky="w", padx=4, pady=(10, 0))
        ttk.Label(box, text="Сумма от").grid(row=1, column=5, sticky="e", pady=(10, 0))
        ttk.Entry(box, textvariable=self.min_var, width=10).grid(row=1, column=6, padx=4,
                                                                 pady=(10, 0))
        ttk.Label(box, text="до").grid(row=1, column=7, pady=(10, 0))
        ttk.Entry(box, textvariable=self.max_var, width=10).grid(row=1, column=8, padx=4,
                                                                 pady=(10, 0))

        ttk.Label(box, text="Текст").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(box, textvariable=self.text_var, width=40).grid(
            row=2, column=1, columnspan=4, sticky="we", padx=4, pady=(10, 0))
        ttk.Label(box, text="ищется в комментарии и названии категории",
                  style="Muted.TLabel").grid(row=2, column=5, columnspan=4, sticky="w",
                                             pady=(10, 0))

        buttons = ttk.Frame(box)
        buttons.grid(row=3, column=0, columnspan=9, sticky="w", pady=(12, 0))
        ttk.Button(buttons, text="Найти", style="Primary.TButton", command=self.search
                   ).pack(side="left")
        ttk.Button(buttons, text="Сбросить фильтры", command=self.reset
                   ).pack(side="left", padx=6)
        self.error_label = ttk.Label(buttons, style="Error.TLabel")
        self.error_label.pack(side="left", padx=10)

    def _build_results(self) -> None:
        box = ttk.LabelFrame(self, text="Результаты", padding=10)
        box.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.tree = make_tree(box, [
            ("date", "Дата", 95, "center"), ("kind", "Тип", 80, "center"),
            ("category", "Категория", 160, "w"), ("amount", "Сумма", 130, "e"),
            ("comment", "Комментарий", 260, "w"),
        ], height=12)
        self.tree.container.grid(row=0, column=0, sticky="nsew")
        for column in COLUMN_TITLES:
            self.tree.heading(column, command=lambda c=column: self.sort(c))
        self.totals_label = ttk.Label(box, style="Section.TLabel")
        self.totals_label.grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Label(box, text="Щёлкните по заголовку столбца, чтобы отсортировать.",
                  style="Muted.TLabel").grid(row=2, column=0, sticky="w")

    # ---------- логика ----------
    def reload_categories(self) -> None:
        kind = KIND_BY_TITLE[self.kind_var.get()]
        self.categories = {c.name: c.id for c in self.service.list_categories(kind)}
        self.category_box.configure(values=[ALL, *self.categories])
        if self.category_var.get() not in self.categories:
            self.category_var.set(ALL)

    def set_period(self, period: str, run: bool = False) -> None:
        today = date.today()
        current = month_key(today)
        if period == "month":
            first, last = month_bounds(current)
        elif period == "prev":
            first, last = month_bounds(shift_month(current, -1))
        elif period == "year":
            first, last = f"{today.year}-01-01", f"{today.year}-12-31"
        else:
            first = last = ""
        self.date_from_var.set(format_date(first) if first else "")
        self.date_to_var.set(format_date(last) if last else "")
        if run:
            self.search()

    def build_filter(self) -> TransactionFilter:
        """Собирает условия из полей формы (пустые поля игнорируются)."""
        def optional_date(text: str) -> date | None:
            return parse_date(text) if text.strip() else None

        def optional_amount(text: str) -> int | None:
            return parse_amount(text) if text.strip() else None

        category = self.category_var.get()
        return TransactionFilter(
            date_from=optional_date(self.date_from_var.get()),
            date_to=optional_date(self.date_to_var.get()),
            kind=KIND_BY_TITLE[self.kind_var.get()],
            category_id=self.categories.get(category) if category != ALL else None,
            min_cents=optional_amount(self.min_var.get()),
            max_cents=optional_amount(self.max_var.get()),
            text=self.text_var.get(),
            sort_by=self.sort_by, descending=self.descending,
        )

    def search(self) -> None:
        try:
            items = self.service.search(self.build_filter())
        except ValidationError as error:
            self.error_label.configure(text=str(error))
            return
        self.error_label.configure(text="")
        self.tree.delete(*self.tree.get_children())
        for t in items:
            self.tree.insert("", "end", iid=str(t.id), tags=(t.kind,), values=(
                format_date(t.op_date), KIND_TITLES[t.kind], t.category_name,
                format_amount(t.signed_cents), t.comment))
        totals = summarize(items)
        self.totals_label.configure(text=(
            f"Найдено: {totals['count']}   ·   Доходы: {format_amount(totals['income'])}"
            f"   ·   Расходы: {format_amount(totals['expense'])}"
            f"   ·   Итого: {format_amount(totals['balance'])}"))
        self._update_headings()
        self.set_status(f"Поиск выполнен: найдено операций — {totals['count']}")

    def sort(self, column: str) -> None:
        if self.sort_by == column:
            self.descending = not self.descending
        else:
            self.sort_by, self.descending = column, column in ("date", "amount")
        self.search()

    def _update_headings(self) -> None:
        for column, title in COLUMN_TITLES.items():
            arrow = (" ▼" if self.descending else " ▲") if column == self.sort_by else ""
            self.tree.heading(column, text=title + arrow)

    def reset(self) -> None:
        self.kind_var.set(ALL)
        self.reload_categories()
        self.category_var.set(ALL)
        for var in (self.min_var, self.max_var, self.text_var):
            var.set("")
        self.sort_by, self.descending = "date", True
        self.set_period("month", run=True)
