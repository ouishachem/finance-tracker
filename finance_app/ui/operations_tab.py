"""Вкладка «Операции» — фича 1: добавление, изменение и удаление доходов и расходов."""

import tkinter as tk
from collections.abc import Callable
from datetime import date, timedelta
from tkinter import messagebox, ttk

from ..transactions import KIND_TITLES, Transaction, TransactionFilter, TransactionService
from ..validators import ValidationError, format_amount, format_date
from .categories_dialog import CategoriesDialog
from .widgets import labeled_entry, make_tree

RECENT_LIMIT = 300


class OperationsTab(ttk.Frame):
    def __init__(self, master: tk.Misc, service: TransactionService,
                 on_data_changed: Callable[[], None], set_status: Callable[[str], None]):
        super().__init__(master, padding=12)
        self.service = service
        self.on_data_changed = on_data_changed
        self.set_status = set_status
        self.editing_id: int | None = None
        self.last_deleted: Transaction | None = None
        self.categories: dict[str, int] = {}

        self.kind_var = tk.StringVar(value="expense")
        self.category_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.date_var = tk.StringVar(value=format_date(date.today()))
        self.comment_var = tk.StringVar()

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_form()
        self._build_list()
        self.reload_categories()
        self.refresh()

    # ---------- построение интерфейса ----------
    def _build_form(self) -> None:
        self.form = ttk.LabelFrame(self, text="Новая операция", padding=12)
        self.form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))

        ttk.Label(self.form, text="Тип").grid(row=0, column=0, sticky="w", pady=4)
        kinds = ttk.Frame(self.form)
        kinds.grid(row=0, column=1, sticky="w")
        for value, title in (("expense", "Расход"), ("income", "Доход")):
            ttk.Radiobutton(kinds, text=title, value=value, variable=self.kind_var,
                            command=self.reload_categories).pack(side="left", padx=(0, 10))

        ttk.Label(self.form, text="Категория").grid(row=1, column=0, sticky="w", pady=4)
        self.category_box = ttk.Combobox(self.form, textvariable=self.category_var,
                                         state="readonly", width=20)
        self.category_box.grid(row=1, column=1, sticky="we", pady=4)
        ttk.Button(self.form, text="Категории…", command=self.open_categories
                   ).grid(row=1, column=2, padx=(8, 0))

        self.amount_entry = labeled_entry(self.form, 2, "Сумма, ₽", self.amount_var,
                                          hint="напр. 1500,50")
        labeled_entry(self.form, 3, "Дата", self.date_var, hint="ДД.ММ.ГГГГ")
        quick = ttk.Frame(self.form)
        quick.grid(row=4, column=1, sticky="w")
        ttk.Button(quick, text="Сегодня", command=lambda: self._set_day(0)).pack(side="left")
        ttk.Button(quick, text="Вчера", command=lambda: self._set_day(-1)
                   ).pack(side="left", padx=(6, 0))
        labeled_entry(self.form, 5, "Комментарий", self.comment_var)
        ttk.Label(self.form, text="(необязательно)", style="Muted.TLabel").grid(
            row=5, column=2, sticky="w", padx=(8, 0))

        self.error_label = ttk.Label(self.form, style="Error.TLabel", wraplength=330)
        self.error_label.grid(row=6, column=0, columnspan=3, sticky="w", pady=(8, 0))

        buttons = ttk.Frame(self.form)
        buttons.grid(row=7, column=0, columnspan=3, sticky="we", pady=(10, 0))
        self.save_button = ttk.Button(buttons, text="Добавить операцию",
                                      style="Primary.TButton", command=self.save)
        self.save_button.pack(side="left")
        self.cancel_button = ttk.Button(buttons, text="Отмена", command=self.cancel_edit)

    def _build_list(self) -> None:
        box = ttk.LabelFrame(self, text="Последние операции", padding=10)
        box.grid(row=0, column=1, sticky="nsew")
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.tree = make_tree(box, [
            ("date", "Дата", 88, "center"), ("kind", "Тип", 64, "center"),
            ("category", "Категория", 140, "w"), ("amount", "Сумма", 108, "e"),
            ("comment", "Комментарий", 150, "w"),
        ], height=16)
        self.tree.container.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda _e: self.start_edit())
        self.tree.bind("<Delete>", lambda _e: self.delete())
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())

        buttons = ttk.Frame(box)
        buttons.grid(row=1, column=0, sticky="we", pady=(8, 0))
        self.edit_button = ttk.Button(buttons, text="Изменить", command=self.start_edit)
        self.edit_button.pack(side="left")
        self.delete_button = ttk.Button(buttons, text="Удалить", command=self.delete)
        self.delete_button.pack(side="left", padx=6)
        self.undo_button = ttk.Button(buttons, text="↶ Отменить удаление", command=self.undo)
        self.undo_button.pack(side="left")
        self.count_label = ttk.Label(buttons, style="Muted.TLabel")
        self.count_label.pack(side="right")
        self._update_buttons()

    # ---------- данные ----------
    def reload_categories(self) -> None:
        kind = self.kind_var.get()
        self.categories = {c.name: c.id for c in self.service.list_categories(kind)}
        names = list(self.categories)
        self.category_box.configure(values=names)
        if self.category_var.get() not in self.categories:
            self.category_var.set(names[0] if names else "")

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        items = self.service.search(TransactionFilter(limit=RECENT_LIMIT))
        for t in items:
            self.tree.insert("", "end", iid=str(t.id), tags=(t.kind,), values=(
                format_date(t.op_date), KIND_TITLES[t.kind], t.category_name,
                format_amount(t.signed_cents), t.comment))
        self.count_label.configure(text=f"Всего: {len(items)}")
        self._update_buttons()

    def _update_buttons(self) -> None:
        has_selection = bool(self.tree.selection())
        state = "normal" if has_selection else "disabled"
        self.edit_button.configure(state=state)
        self.delete_button.configure(state=state)
        self.undo_button.configure(state="normal" if self.last_deleted else "disabled")

    def _set_day(self, offset: int) -> None:
        self.date_var.set(format_date(date.today() + timedelta(days=offset)))

    # ---------- действия ----------
    def save(self) -> None:
        category_id = self.categories.get(self.category_var.get())
        try:
            if self.editing_id is None:
                self.service.add_transaction(category_id, self.amount_var.get(),
                                             self.date_var.get(), self.comment_var.get())
                message = "Операция добавлена"
            else:
                self.service.update_transaction(self.editing_id, category_id,
                                                self.amount_var.get(), self.date_var.get(),
                                                self.comment_var.get())
                message = "Изменения сохранены"
        except ValidationError as error:
            self.error_label.configure(text=str(error))
            return
        self.error_label.configure(text="")
        self.cancel_edit()
        self.on_data_changed()
        self.set_status(message)

    def start_edit(self) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        transaction = self.service.get_transaction(int(selected[0]))
        if transaction is None:
            return
        self.editing_id = transaction.id
        self.kind_var.set(transaction.kind)
        self.reload_categories()
        self.category_var.set(transaction.category_name)
        self.amount_var.set(format_amount(transaction.amount_cents, with_currency=False))
        self.date_var.set(format_date(transaction.op_date))
        self.comment_var.set(transaction.comment)
        self.error_label.configure(text="")
        self.form.configure(text="Редактирование операции")
        self.save_button.configure(text="Сохранить изменения")
        self.cancel_button.pack(side="left", padx=(6, 0))
        self.set_status("Режим редактирования: измените поля и нажмите «Сохранить изменения»")

    def cancel_edit(self) -> None:
        self.editing_id = None
        self.amount_var.set("")
        self.comment_var.set("")
        self.error_label.configure(text="")
        self.form.configure(text="Новая операция")
        self.save_button.configure(text="Добавить операцию")
        self.cancel_button.pack_forget()
        self.amount_entry.focus_set()

    def delete(self) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        if not messagebox.askyesno(
                "Удаление операции",
                f"Удалить операцию «{values[2]}» на сумму {values[3]} от {values[0]}?\n"
                "Удаление можно будет отменить кнопкой «Отменить удаление».",
                parent=self):
            return
        self.last_deleted = self.service.delete_transaction(int(selected[0]))
        if self.editing_id == self.last_deleted.id:
            self.cancel_edit()
        self.on_data_changed()
        self.set_status("Операция удалена. Нажмите «Отменить удаление», чтобы вернуть её")

    def undo(self) -> None:
        if self.last_deleted is None:
            return
        self.service.restore_transaction(self.last_deleted)
        self.last_deleted = None
        self.on_data_changed()
        self.set_status("Удаление отменено, операция восстановлена")

    def open_categories(self) -> None:
        CategoriesDialog(self, self.service, on_change=self._categories_changed)

    def _categories_changed(self) -> None:
        self.reload_categories()
        self.on_data_changed()
