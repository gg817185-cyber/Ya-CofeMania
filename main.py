import sys
import os
import sqlite3

from PyQt6 import uic
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QLineEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QPushButton,
    QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


DB_NAME = "coffee.sqlite"
UI_FILE = "main.ui"


class CoffeeApp(QMainWindow):
    def __init__(self):
        super().__init__()

        ui_path = os.path.join(os.path.dirname(__file__), UI_FILE)
        uic.loadUi(ui_path, self)

        self.all_rows = []
        self.filtered_rows = []

        self.add_search_bar()
        self.apply_stylesheet()
        self.setup_table()
        self.load_data()

    def add_search_bar(self):
        """Добавляет поисковую строку над таблицей."""
        search_widget = QWidget()
        search_layout = QHBoxLayout(search_widget)

        label = QLabel("🔍 Поиск:")
        label.setFont(QFont("Arial", 11))

        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText(
            "Введите название или вкус кофе...")
        self.search_field.setMinimumHeight(35)
        self.search_field.setFont(QFont("Arial", 10))
        self.search_field.textChanged.connect(self.filter_table)

        clear_btn = QPushButton("✕ Очистить")
        clear_btn.setMaximumWidth(100)
        clear_btn.clicked.connect(lambda: self.search_field.clear())

        search_layout.addWidget(label)
        search_layout.addWidget(self.search_field)
        search_layout.addWidget(clear_btn)

        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.addWidget(search_widget)
        main_layout.addWidget(self.tableWidget)
        self.setCentralWidget(main_widget)

    def apply_stylesheet(self):
        stylesheet = """
            QMainWindow {
                background-color: #2b2b2b;
            }
            QTableWidget {
                background-color: #353535;
                alternate-background-color: #2d2d2d;
                gridline-color: #454545;
                color: #e0e0e0;
                border: none;
            }
            QTableWidget::item:selected {
                background-color: #0078d4;
                color: white;
            }
            QHeaderView::section {
                background-color: #1e1e1e;
                color: #e0e0e0;
                padding: 5px;
                border: none;
                border-right: 1px solid #454545;
                border-bottom: 1px solid #454545;
                font-weight: bold;
            }
            QLineEdit {
                background-color: #454545;
                color: #e0e0e0;
                border: 2px solid #0078d4;
                border-radius: 5px;
                padding: 5px;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1084d7;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QStatusBar {
                background-color: #1e1e1e;
                color: #e0e0e0;
            }
            QLabel {
                color: #e0e0e0;
            }
        """
        self.setStyleSheet(stylesheet)

    def setup_table(self):
        """Настраивает внешний вид таблицы."""
        self.tableWidget.verticalHeader().setVisible(False)

        self.tableWidget.setAlternatingRowColors(True)

        header = self.tableWidget.horizontalHeader()

        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

        # Название, степень обжарки, молотый/зёрна — по содержимому
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        # Цена и объём — по содержимому
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)

        # Улучшенная высота строк
        self.tableWidget.verticalHeader().setDefaultSectionSize(35)

    def load_data(self):
        """Загружает данные из SQLite базы и выводит в таблицу."""
        db_path = os.path.join(os.path.dirname(__file__), DB_NAME)

        if not os.path.exists(db_path):
            QMessageBox.critical(
                self,
                "Ошибка",
                f"Файл базы данных «{DB_NAME}» не найден!\n\n"
                f"Сначала запустите create_db.py для создания базы.",
            )
            return

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, sort_name, roast_degree, ground_or_beans,
                       taste_description, price, package_volume
                FROM coffee
                ORDER BY id
            """
            )
            self.all_rows = cursor.fetchall()
            conn.close()
        except sqlite3.Error as e:
            QMessageBox.critical(
                self, "Ошибка БД", f"Не удалось прочитать данные:\n{e}"
            )
            return

        self.filtered_rows = self.all_rows
        self.display_table(self.filtered_rows)

    def display_table(self, rows):
        """Отображает строки в таблице."""
        self.tableWidget.setRowCount(len(rows))

        for row_idx, row_data in enumerate(rows):
            for col_idx, value in enumerate(row_data):
                # Форматирование цены
                if col_idx == 5:  # цена
                    text = f"{value:,.2f} ₽".replace(",", " ")
                elif col_idx == 6:  # объём
                    text = f"{value} г"
                elif col_idx == 0:  # ID — как число
                    text = str(int(value))
                else:
                    text = str(value)

                item = QTableWidgetItem(text)
                item.setFont(QFont("Arial", 10))

                # Числовое значение для правильной сортировки ID
                if col_idx == 0:
                    item.setData(Qt.ItemDataRole.UserRole, int(value))

                # Центрирование для числовых столбцов
                if col_idx in [0, 2, 5, 6]:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                self.tableWidget.setItem(row_idx, col_idx, item)

        # Обновляем статусбар
        self.statusbar.showMessage(
            f"Загружено: {len(rows)} из {len(self.all_rows)} записей"
        )

    def filter_table(self):
        """Фильтрует таблицу по поисковому запросу."""
        query = self.search_field.text().lower()

        if not query:
            self.filtered_rows = self.all_rows
        else:
            self.filtered_rows = [
                row
                for row in self.all_rows
                if query in str(row[1]).lower()  # название
                or query in str(row[4]).lower()  # вкус
                or query in str(row[2]).lower()  # степень обжарки
            ]

        self.display_table(self.filtered_rows)


def main():
    app = QApplication(sys.argv)

    # Стиль приложения
    app.setStyle("Fusion")

    window = CoffeeApp()
    window.setWindowTitle("☕ Каталог Кофе")
    window.setGeometry(100, 100, 1200, 600)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
