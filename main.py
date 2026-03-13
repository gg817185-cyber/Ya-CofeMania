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
    QDialog,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


DB_NAME = "coffee.sqlite"
UI_FILE = "main.ui"
ADD_EDIT_FORM_FILE = "addEditCoffeeForm.ui"


class AddEditCoffeeDialog(QDialog):
    """Диалог для добавления и редактирования записи о кофе."""

    def __init__(self, parent=None, coffee_id=None, coffee_data=None):
        super().__init__(parent)

        ui_path = os.path.join(os.path.dirname(__file__), ADD_EDIT_FORM_FILE)
        uic.loadUi(ui_path, self)

        self.coffee_id = coffee_id

        self.saveButton.clicked.connect(self.accept)
        self.cancelButton.clicked.connect(self.reject)

        if coffee_data:
            self.load_coffee_data(coffee_data)
            self.setWindowTitle("✏️ Изменить")
        else:
            self.setWindowTitle("➕ Добавить")

    def load_coffee_data(self, data):
        """Загружает данные кофе в форму."""
        self.nameEdit.setText(str(data[1]))
        self.roastCombo.setCurrentText(str(data[2]))
        self.typeCombo.setCurrentText(str(data[3]))
        self.tasteEdit.setPlainText(str(data[4]))
        self.priceEdit.setValue(float(data[5]))
        self.volumeEdit.setValue(int(data[6]))

    def get_coffee_data(self):
        """Возвращает введённые данные."""
        return {
            "sort_name": self.nameEdit.text(),
            "roast_degree": self.roastCombo.currentText(),
            "ground_or_beans": self.typeCombo.currentText(),
            "taste_description": self.tasteEdit.toPlainText(),
            "price": self.priceEdit.value(),
            "package_volume": self.volumeEdit.value(),
        }


class CoffeeApp(QMainWindow):
    def __init__(self):
        super().__init__()

        ui_path = os.path.join(os.path.dirname(__file__), UI_FILE)
        uic.loadUi(ui_path, self)

        self.all_rows = []
        self.filtered_rows = []

        self.add_search_bar()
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

        add_btn = QPushButton("➕ Добавить")
        add_btn.setMaximumWidth(120)
        add_btn.clicked.connect(self.open_add_dialog)

        edit_btn = QPushButton("✏️ Изменить")
        edit_btn.setMaximumWidth(130)
        edit_btn.clicked.connect(self.open_edit_dialog)

        delete_btn = QPushButton("🗑️ Удалить")
        delete_btn.setMaximumWidth(100)
        delete_btn.clicked.connect(self.delete_coffee)

        search_layout.addWidget(label)
        search_layout.addWidget(self.search_field)
        search_layout.addWidget(clear_btn)
        search_layout.addWidget(add_btn)
        search_layout.addWidget(edit_btn)
        search_layout.addWidget(delete_btn)

        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.addWidget(search_widget)
        main_layout.addWidget(self.tableWidget)
        self.setCentralWidget(main_widget)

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

    def open_add_dialog(self):
        """Открывает диалог добавления нового кофе."""
        dialog = AddEditCoffeeDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_coffee_data()
            self.save_coffee_to_db(data)
            self.load_data()

    def open_edit_dialog(self):
        """Открывает диалог редактирования выбранной записи."""
        current_row = self.tableWidget.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Предупреждение", "Выберите запись для редактирования!")
            return

        # Получаем ID кофе из текущей строки
        coffee_id = int(self.tableWidget.item(current_row, 0).text())

        # Находим полные данные кофе
        coffee_data = None
        for row in self.all_rows:
            if row[0] == coffee_id:
                coffee_data = row
                break

        if not coffee_data:
            QMessageBox.critical(self, "Ошибка", "Не удалось найти данные кофе!")
            return

        dialog = AddEditCoffeeDialog(self, coffee_id, coffee_data)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_coffee_data()
            self.update_coffee_in_db(coffee_id, data)
            self.load_data()

    def delete_coffee(self):
        """Удаляет выбранную запись."""
        current_row = self.tableWidget.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Предупреждение", "Выберите запись для удаления!")
            return

        coffee_id = int(self.tableWidget.item(current_row, 0).text())
        coffee_name = self.tableWidget.item(current_row, 1).text()

        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Вы уверены, что хотите удалить «{coffee_name}»?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.delete_coffee_from_db(coffee_id)
            self.load_data()

    def save_coffee_to_db(self, data):
        """Сохраняет новую запись в БД."""
        db_path = os.path.join(os.path.dirname(__file__), DB_NAME)
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO coffee
                (sort_name, roast_degree, ground_or_beans, taste_description, price, package_volume)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    data["sort_name"],
                    data["roast_degree"],
                    data["ground_or_beans"],
                    data["taste_description"],
                    data["price"],
                    data["package_volume"],
                ),
            )
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Успешно", "Кофе успешно добавлен!")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось добавить кофе:\n{e}")

    def update_coffee_in_db(self, coffee_id, data):
        """Обновляет запись в БД."""
        db_path = os.path.join(os.path.dirname(__file__), DB_NAME)
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE coffee
                SET sort_name = ?, roast_degree = ?, ground_or_beans = ?,
                    taste_description = ?, price = ?, package_volume = ?
                WHERE id = ?
            """,
                (
                    data["sort_name"],
                    data["roast_degree"],
                    data["ground_or_beans"],
                    data["taste_description"],
                    data["price"],
                    data["package_volume"],
                    coffee_id,
                ),
            )
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Успешно", "Кофе успешно обновлён!")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось обновить кофе:\n{e}")

    def delete_coffee_from_db(self, coffee_id):
        """Удаляет запись из БД и переиндексирует ID."""
        db_path = os.path.join(os.path.dirname(__file__), DB_NAME)
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Удаляем запись
            cursor.execute("DELETE FROM coffee WHERE id = ?", (coffee_id,))
            
            # Переиндексируем ID: все записи после удалённого смещаются на -1
            cursor.execute(
                """
                UPDATE coffee
                SET id = id - 1
                WHERE id > ?
                """,
                (coffee_id,)
            )
            
            # Обновляем sqlite_sequence для правильной работы AUTOINCREMENT
            cursor.execute("SELECT MAX(id) FROM coffee")
            max_id = cursor.fetchone()[0]
            
            if max_id is None:
                # Если таблица пуста, сбрасываем sequence на 0
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='coffee'")
            else:
                # Устанавливаем sequence равным максимальному ID
                cursor.execute("UPDATE sqlite_sequence SET seq = ? WHERE name = 'coffee'", (max_id,))
            
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Успешно", "Кофе успешно удалён!")
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось удалить кофе:\n{e}")


def main():
    app = QApplication(sys.argv)

    window = CoffeeApp()
    window.setWindowTitle("☕ Каталог Кофе")
    window.setGeometry(100, 100, 1200, 600)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
