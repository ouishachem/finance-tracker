"""Точка входа: python main.py"""

from finance_app.app import FinanceApp


def main() -> None:
    app = FinanceApp()
    app.mainloop()


if __name__ == "__main__":
    main()
