"""Вкладка «Статистика» — фича 3: итоги месяца, диаграмма, бюджеты, экспорт отчёта."""

import tkinter as tk
from collections.abc import Callable
from datetime import date
from tkinter import filedialog, ttk

from ..analytics import AnalyticsService, CategoryTotal
from ..transactions import TransactionService
from ..validators import ValidationError, format_amount, month_key, month_title, shift_month
from . import theme
from .widgets import make_tree

BAR_COLORS = ["#2563EB", "#0891B2", "#7C3AED", "#DB2777", "#EA580C",
              "#65A30D", "#CA8A04", "#475569"]
STATE_TITLES = {"ok": "в норме", "warning": "почти исчерпан", "over": "превышен"}


class StatsTab(ttk.Frame):
    def __init__(self, master: tk.Misc, analytics: AnalyticsService,
                 transactions: TransactionService, set_status: Callable[[str], None]):
        super().__init__(master, padding=12)
        self.analytics = analytics
        self.transactions = transactions
        self.set_status = set_status
        self.month = month_key(date.today())
        self.expense_categories: dict[str, int] = {}
        self.chart_items: list[CategoryTotal] = []

        self.budget_category_var = tk.StringVar()
        self.budget_limit_var = tk.StringVar()

        self.columnconfigure(0, weight=1, uniform="half")
        self.columnconfigure(1, weight=1, uniform="half")
        self.rowconfigure(2, weight=1)
        self._build_toolbar()
        self._build_cards()
        self._build_chart()
        self._build_budgets()
        self.refresh()

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self)
        bar.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Button(bar, text="◀", width=3, command=lambda: self.change_month(-1)).pack(side="left")
        self.month_label = ttk.Label(bar, style="Month.TLabel", width=16, anchor="center")
        self.month_label.pack(side="left", padx=6)
        ttk.Button(bar, text="▶", width=3, command=lambda: self.change_month(1)).pack(side="left")
        ttk.Button(bar, text="Текущий месяц", command=self.go_current).pack(side="left", padx=10)
        ttk.Button(bar, text="Экспорт отчёта в CSV…", style="Primary.TButton",
                   command=self.export).pack(side="right")

    def _build_cards(self) -> None:
        cards = ttk.Frame(self)
        cards.grid(row=1, column=0, columnspan=2, sticky="we", pady=10)
        self.card_values: dict[str, ttk.Label] = {}
        specs = [("income", "Доходы", "Income.CardValue.TLabel"),
                 ("expense", "Расходы", "Expense.CardValue.TLabel"),
                 ("balance", "Баланс месяца", "CardValue.TLabel"),
                 ("count", "Операций", "CardValue.TLabel")]
        for index, (key, title, style) in enumerate(specs):
            card = ttk.Frame(cards, style="Card.TFrame", padding=(14, 10))
            card.grid(row=0, column=index, sticky="we", padx=(0 if index == 0 else 8, 0))
            cards.columnconfigure(index, weight=1)
            ttk.Label(card, text=title, style="CardMuted.TLabel").pack(anchor="w")
            value = ttk.Label(card, style=style)
            value.pack(anchor="w")
            self.card_values[key] = value

    def _build_chart(self) -> None:
        box = ttk.LabelFrame(self, text="Расходы по категориям", padding=8)
        box.grid(row=2, column=0, sticky="nsew", padx=(0, 10))
        self.canvas = tk.Canvas(box, background="white", highlightthickness=0, height=300)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self.draw_chart())

    def _build_budgets(self) -> None:
        box = ttk.LabelFrame(self, text="Бюджеты на месяц", padding=8)
        box.grid(row=2, column=1, sticky="nsew")
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.budget_tree = make_tree(box, [
            ("category", "Категория", 110, "w"), ("limit", "Лимит", 80, "e"),
            ("spent", "Потрачено", 105, "e"), ("percent", "%", 45, "e"),
            ("state", "Статус", 135, "center"),
        ], height=7, stretch_column="category")
        self.budget_tree.container.grid(row=0, column=0, columnspan=3, sticky="nsew")

        form = ttk.Frame(box)
        form.grid(row=1, column=0, sticky="we", pady=(8, 0))
        self.budget_category_box = ttk.Combobox(form, textvariable=self.budget_category_var,
                                                state="readonly", width=14)
        self.budget_category_box.pack(side="left")
        ttk.Entry(form, textvariable=self.budget_limit_var, width=9).pack(side="left", padx=6)
        ttk.Button(form, text="Установить лимит", style="Primary.TButton",
                   command=self.set_budget).pack(side="left")
        ttk.Button(form, text="Удалить", command=self.delete_budget).pack(side="left", padx=6)
        self.budget_error = ttk.Label(box, style="Error.TLabel", wraplength=420)
        self.budget_error.grid(row=2, column=0, sticky="w")
        ttk.Label(box, style="Muted.TLabel", wraplength=420, text=(
            "Выберите категорию расходов и введите лимит в рублях. Статус «почти "
            "исчерпан» появляется при 80 % лимита.")).grid(row=3, column=0, sticky="w")

    # ---------- обновление ----------
    def change_month(self, delta: int) -> None:
        self.month = shift_month(self.month, delta)
        self.refresh()

    def go_current(self) -> None:
        self.month = month_key(date.today())
        self.refresh()

    def refresh(self) -> None:
        summary = self.analytics.month_summary(self.month)
        self.month_label.configure(text=month_title(self.month))
        self.card_values["income"].configure(text=format_amount(summary.income_cents))
        self.card_values["expense"].configure(text=format_amount(summary.expense_cents))
        balance_style = ("Income.CardValue.TLabel" if summary.balance_cents >= 0
                         else "Expense.CardValue.TLabel")
        self.card_values["balance"].configure(text=format_amount(summary.balance_cents),
                                              style=balance_style)
        self.card_values["count"].configure(text=str(summary.count))
        self.chart_items = summary.expense_by_category
        self.draw_chart()

        self.expense_categories = {c.name: c.id
                                   for c in self.transactions.list_categories("expense")}
        self.budget_category_box.configure(values=list(self.expense_categories))
        if self.budget_category_var.get() not in self.expense_categories:
            self.budget_category_var.set(next(iter(self.expense_categories), ""))
        self.budget_tree.delete(*self.budget_tree.get_children())
        for status in self.analytics.budget_statuses(self.month):
            self.budget_tree.insert("", "end", iid=str(status.budget_id), tags=(status.state,),
                                    values=(status.category_name,
                                            format_amount(status.limit_cents, False),
                                            format_amount(status.spent_cents, False),
                                            f"{status.percent:.0f}",
                                            STATE_TITLES[status.state]))

    def draw_chart(self) -> None:
        """Горизонтальная столбчатая диаграмма расходов по категориям."""
        canvas = self.canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        if not self.chart_items:
            canvas.create_text(width / 2, 120, text="В этом месяце расходов нет",
                               fill=theme.MUTED, font=(theme.FAMILY, 11))
            return
        label_width, value_width, top, row_height = 150, 175, 14, 34
        bar_area = max(width - label_width - value_width - 20, 50)
        maximum = self.chart_items[0].total_cents
        for index, item in enumerate(self.chart_items[:8]):
            y = top + index * row_height
            bar_length = max(int(bar_area * item.total_cents / maximum), 2)
            color = BAR_COLORS[index % len(BAR_COLORS)]
            canvas.create_text(label_width - 8, y + 11, text=item.name, anchor="e",
                               font=(theme.FAMILY, 10), fill=theme.TEXT)
            canvas.create_rectangle(label_width, y, label_width + bar_length, y + 22,
                                    fill=color, outline="")
            caption = f"{format_amount(item.total_cents)}  ({item.share_percent:g} %)"
            canvas.create_text(label_width + bar_length + 8, y + 11, anchor="w", text=caption,
                               font=(theme.FAMILY, 10), fill=theme.TEXT)

    # ---------- действия ----------
    def set_budget(self) -> None:
        try:
            self.analytics.set_budget(self.expense_categories.get(self.budget_category_var.get()),
                                      self.month, self.budget_limit_var.get())
        except ValidationError as error:
            self.budget_error.configure(text=str(error))
            return
        self.budget_error.configure(text="")
        self.budget_limit_var.set("")
        self.refresh()
        self.set_status(f"Лимит для «{self.budget_category_var.get()}» сохранён")

    def delete_budget(self) -> None:
        selected = self.budget_tree.selection()
        if not selected:
            self.budget_error.configure(text="Выберите бюджет в таблице.")
            return
        self.analytics.delete_budget(int(selected[0]))
        self.budget_error.configure(text="")
        self.refresh()
        self.set_status("Бюджет удалён")

    def export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self, title="Сохранить отчёт", defaultextension=".csv",
            initialfile=f"Отчёт_{self.month}.csv", filetypes=[("CSV (Excel)", "*.csv")])
        if not path:
            return
        self.analytics.export_month_report(self.month, path)
        self.set_status(f"Отчёт за {month_title(self.month)} сохранён: {path}")
