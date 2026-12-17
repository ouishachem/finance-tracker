"""Единый визуальный стиль: цвета, шрифты и стили ttk-виджетов."""

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

BG = "#F4F6FA"
CARD = "#FFFFFF"
TEXT = "#1F2937"
MUTED = "#6B7280"
BORDER = "#D9DEE7"
PRIMARY = "#2563EB"
PRIMARY_DARK = "#1D4ED8"
INCOME = "#15803D"
EXPENSE = "#B91C1C"
WARNING = "#B45309"
ERROR = "#DC2626"
HEADER_BG = "#1E3A8A"
SELECT_BG = "#DBEAFE"

FAMILY = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"


def apply_theme(root: tk.Tk) -> None:
    """Настраивает шрифты и стили для всего приложения."""
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(name).configure(family=FAMILY, size=10)
    root.configure(background=BG)
    root.option_add("*TCombobox*Listbox.font", (FAMILY, 10))

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=TEXT, font=(FAMILY, 10))
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD, relief="solid", borderwidth=1)
    style.configure("Header.TFrame", background=HEADER_BG)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    style.configure("Title.TLabel", font=(FAMILY, 18, "bold"), background=CARD)
    style.configure("Section.TLabel", font=(FAMILY, 11, "bold"))
    style.configure("Error.TLabel", foreground=ERROR, background=BG)
    style.configure("CardError.TLabel", foreground=ERROR, background=CARD)
    style.configure("HeaderTitle.TLabel", background=HEADER_BG, foreground="white",
                    font=(FAMILY, 14, "bold"))
    style.configure("Header.TLabel", background=HEADER_BG, foreground="#DBEAFE",
                    font=(FAMILY, 10))
    style.configure("HeaderValue.TLabel", background=HEADER_BG, foreground="white",
                    font=(FAMILY, 11, "bold"))
    style.configure("Status.TLabel", background="#E5E9F0", foreground=TEXT, padding=(10, 4))
    style.configure("CardValue.TLabel", background=CARD, font=(FAMILY, 16, "bold"))
    style.configure("Income.CardValue.TLabel", foreground=INCOME)
    style.configure("Expense.CardValue.TLabel", foreground=EXPENSE)
    style.configure("Month.TLabel", font=(FAMILY, 13, "bold"))

    style.configure("TLabelframe", background=BG, bordercolor=BORDER)
    style.configure("TLabelframe.Label", background=BG, foreground=TEXT,
                    font=(FAMILY, 10, "bold"))
    style.configure("TButton", padding=(10, 5))
    style.configure("Primary.TButton", background=PRIMARY, foreground="white",
                    bordercolor=PRIMARY, font=(FAMILY, 10, "bold"))
    style.map("Primary.TButton",
              background=[("disabled", "#93C5FD"), ("active", PRIMARY_DARK)],
              foreground=[("disabled", "white")])
    style.configure("Header.TButton", background="#3B5BBF", foreground="white",
                    bordercolor="#3B5BBF")
    style.map("Header.TButton", background=[("active", "#4B6BD0")])
    style.configure("Link.TButton", background=CARD, foreground=PRIMARY, borderwidth=0,
                    padding=(0, 2))
    style.map("Link.TButton", background=[("active", CARD)],
              foreground=[("active", PRIMARY_DARK)])
    style.configure("TEntry", padding=(6, 4), fieldbackground="white")
    style.configure("TCombobox", padding=(6, 4))
    style.map("TCombobox", fieldbackground=[("readonly", "white")])
    style.configure("TRadiobutton", background=BG)
    style.configure("Card.TRadiobutton", background=CARD)
    style.configure("Card.TCheckbutton", background=CARD)
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 7), font=(FAMILY, 10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", CARD)],
              foreground=[("selected", PRIMARY)])
    style.configure("Treeview", rowheight=26, fieldbackground="white", background="white")
    style.configure("Treeview.Heading", font=(FAMILY, 10, "bold"), padding=(6, 4))
    style.map("Treeview", background=[("selected", SELECT_BG)],
              foreground=[("selected", TEXT)])
