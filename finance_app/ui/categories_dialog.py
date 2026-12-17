"""Диалог управления категориями (часть фичи 1)."""

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from ..transactions import KIND_TITLES, TransactionService
from ..validators import ValidationError
from .widgets import make_tree


class CategoriesDialog(tk.Toplevel):
    """Модальное окно: список категорий, добавление и удаление."""

    def __init__(self, master: tk.Misc, service: TransactionService,
                 on_change: Callable[[], None]):
        super().__init__(master)
        self.service = service
        self.on_change = on_change
        self.title("Категории")
        self.geometry("540x540")
        self.transient(master.winfo_toplevel())
        self.configure(padx=14, pady=14)

        self.tree = make_tree(self, [("name", "Название", 300, "w"),
                                     ("kind", "Тип", 110, "center")], height=10)
        self.tree.container.pack(fill="both", expand=True)

        form = ttk.LabelFrame(self, text="Новая категория", padding=10)
        form.pack(fill="x", pady=(10, 0))
        self.name_var = tk.StringVar()
        self.kind_var = tk.StringVar(value="expense")
        ttk.Entry(form, textvariable=self.name_var, width=24).grid(row=0, column=0, padx=(0, 8))
        ttk.Radiobutton(form, text="Расход", value="expense", variable=self.kind_var
                        ).grid(row=0, column=1)
        ttk.Radiobutton(form, text="Доход", value="income", variable=self.kind_var
                        ).grid(row=0, column=2, padx=(4, 8))
        ttk.Button(form, text="Добавить", style="Primary.TButton", command=self.add
                   ).grid(row=0, column=3)
        self.error_label = ttk.Label(self, style="Error.TLabel", wraplength=420)
        self.error_label.pack(fill="x", pady=(6, 0))

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", pady=(6, 0))
        ttk.Button(buttons, text="Удалить выбранную", command=self.delete).pack(side="left")
        ttk.Button(buttons, text="Закрыть", command=self.destroy).pack(side="right")

        self.refresh()
        self.grab_set()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for category in self.service.list_categories():
            self.tree.insert("", "end", iid=str(category.id), tags=(category.kind,),
                             values=(category.name, KIND_TITLES[category.kind]))

    def add(self) -> None:
        try:
            self.service.add_category(self.name_var.get(), self.kind_var.get())
        except ValidationError as error:
            self.error_label.configure(text=str(error))
            return
        self.error_label.configure(text="")
        self.name_var.set("")
        self.refresh()
        self.on_change()

    def delete(self) -> None:
        selected = self.tree.selection()
        if not selected:
            self.error_label.configure(text="Сначала выберите категорию в списке.")
            return
        name = self.tree.item(selected[0], "values")[0]
        if not messagebox.askyesno("Удаление категории",
                                   f"Удалить категорию «{name}»?", parent=self):
            return
        try:
            self.service.delete_category(int(selected[0]))
        except ValidationError as error:
            self.error_label.configure(text=str(error))
            return
        self.error_label.configure(text="")
        self.refresh()
        self.on_change()
