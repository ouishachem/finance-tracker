"""Окно справки (F1)."""

import tkinter as tk
from tkinter import ttk

from . import theme

HELP_TEXT = """Финансовый учёт — справка

Вкладка «Операции»
  • Выберите тип (Расход или Доход), категорию, введите сумму и дату и нажмите «Добавить операцию».
  • Сумму можно вводить с копейками через запятую: 1500,50.
  • Дата вводится в формате ДД.ММ.ГГГГ; кнопки «Сегодня» и «Вчера» подставляют её автоматически.
  • Чтобы изменить операцию, дважды щёлкните по ней или нажмите «Изменить».
  • Удалённую операцию можно вернуть кнопкой «Отменить удаление».
  • Кнопка «Категории…» открывает список категорий: можно добавить свою или удалить неиспользуемую.

Вкладка «Поиск»
  • Задайте любые условия: период, тип, категорию, диапазон суммы, текст.
  • Пустые поля не учитываются. Кнопки «Этот месяц», «Прошлый месяц» и др. сразу выполняют поиск.
  • Под таблицей показаны итоги по найденным операциям.
  • Щелчок по заголовку столбца сортирует результаты.

Вкладка «Статистика»
  • Стрелки ◀ ▶ переключают месяц.
  • Карточки показывают доходы, расходы и баланс за месяц, диаграмма — расходы по категориям.
  • В блоке «Бюджеты» можно задать лимит расходов по категории. При 80 % лимита статус меняется
    на «почти исчерпан», при превышении — на «превышен».
  • «Экспорт отчёта в CSV…» сохраняет отчёт за месяц; файл открывается в Excel.

Горячие клавиши
  • F1 — справка; Enter — вход на экране авторизации; Delete — удалить выбранную операцию.
"""


class HelpWindow(tk.Toplevel):
    def __init__(self, master: tk.Misc):
        super().__init__(master)
        self.title("Справка")
        self.geometry("640x520")
        self.transient(master.winfo_toplevel())
        text = tk.Text(self, wrap="word", padx=16, pady=12, relief="flat",
                       font=(theme.FAMILY, 10), background="white")
        text.insert("1.0", HELP_TEXT)
        text.tag_add("title", "1.0", "1.end")
        text.tag_configure("title", font=(theme.FAMILY, 13, "bold"))
        for line_no, line in enumerate(HELP_TEXT.splitlines(), start=1):
            if line.startswith(("Вкладка", "Горячие")):
                text.tag_add("section", f"{line_no}.0", f"{line_no}.end")
        text.tag_configure("section", font=(theme.FAMILY, 11, "bold"), foreground=theme.PRIMARY)
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)
        ttk.Button(self, text="Закрыть", command=self.destroy).pack(pady=8)
