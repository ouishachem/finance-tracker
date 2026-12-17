"""Тесты интерфейса: сценарии на реальных окнах Tkinter (TC-31–TC-35).

Если графический дисплей недоступен (например, на сервере без экрана), тесты пропускаются.
"""

import tkinter as tk
import unittest

import support
from finance_app.app import FinanceApp
from finance_app.ui.login_view import LoginView
from finance_app.ui.main_view import MainView


def display_available() -> bool:
    try:
        root = tk.Tk()
        root.destroy()
        return True
    except tk.TclError:
        return False


@unittest.skipUnless(display_available(), "нет графического дисплея")
class InterfaceTests(unittest.TestCase):
    def setUp(self):
        support.fresh_test_database()
        self.app = FinanceApp(support.TEST_DB_PATH)
        self.app.withdraw()
        self.app.update()

    def tearDown(self):
        self.app.destroy()

    def register_via_ui(self):
        view = self.app.view
        view.toggle_mode()
        view.login_var.set("student")
        view.password_var.set("secret1")
        view.confirm_var.set("secret1")
        view.submit()
        self.app.update()
        return self.app.view

    def test_tc31_empty_login_shows_error(self):
        view = self.app.view
        view.submit()
        self.assertIsInstance(self.app.view, LoginView)
        self.assertEqual(view.error_label.cget("text"), "Введите логин и пароль.")

    def test_tc32_registration_opens_main_window(self):
        main = self.register_via_ui()
        self.assertIsInstance(main, MainView)
        tabs = [main.notebook.tab(t, "text").strip() for t in main.notebook.tabs()]
        self.assertEqual(tabs, ["Операции", "Поиск", "Статистика"])

    def test_tc33_add_operation_updates_table_and_balance(self):
        main = self.register_via_ui()
        ops = main.operations_tab
        ops.kind_var.set("income")
        ops.reload_categories()
        ops.amount_var.set("1500")
        ops.save()
        self.assertEqual(len(ops.tree.get_children()), 1)
        self.assertEqual(main.balance_label.cget("text"), "1 500,00 ₽")
        self.assertIn("добавлена", main.status_bar.cget("text"))

    def test_tc34_invalid_amount_shows_error(self):
        main = self.register_via_ui()
        ops = main.operations_tab
        ops.amount_var.set("сто рублей")
        ops.save()
        self.assertIn("Сумма должна быть", ops.error_label.cget("text"))
        self.assertEqual(ops.tree.get_children(), ())

    def test_tc35_buttons_disabled_without_selection(self):
        main = self.register_via_ui()
        ops = main.operations_tab
        ops.amount_var.set("100")
        ops.save()
        self.assertEqual(str(ops.edit_button.cget("state")), "disabled")
        self.assertEqual(str(ops.undo_button.cget("state")), "disabled")
        ops.tree.selection_set(ops.tree.get_children()[0])
        self.app.update()
        self.assertEqual(str(ops.delete_button.cget("state")), "normal")


if __name__ == "__main__":
    unittest.main()
