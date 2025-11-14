from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QGridLayout,
    QApplication,
    QFrame,
    QHBoxLayout,
    QScrollArea,
)
from PyQt5.QtGui import QColor, QPalette, QFont
from PyQt5.QtCore import Qt
import sys


class GridVisualizer(QWidget):
    def __init__(self, rows, cols, values_1, values_2, row_values, ui):
        super().__init__()
        self.rows = rows
        self.cols = cols
        self.values_1 = values_1
        self.values_2 = values_2
        self.row_values = row_values
        self.ui = ui
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Grid Viewer - 2 Hàng 8 Cột")
        self.setMinimumSize(800, 500)
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(
            """
            QWidget {
                background-color: #2b2b2b;
                color: white;
                font-family: 'Segoe UI';
            }
            QLabel {
                color: white;
                font-size: 14px;
            }
            QPushButton {
                background-color: #3c3f41;
                border: 1px solid #5c5c5c;
                border-radius: 8px;
                padding: 8px 16px;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4c8bf5;
            }
            QPushButton:pressed {
                background-color: #357abd;
            }
        """
        )

        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("🔹 Grid Viewer — 2 Hàng 8 Cột")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #4c8bf5; margin-bottom: 10px;"
        )
        main_layout.addWidget(title)

        info_layout = QHBoxLayout()

        info_1 = QLabel(f"Hàng 1 (VALUES_1): {self.values_1}")
        info_1.setStyleSheet("font-size: 12px; color: #4CAF50; font-weight: bold;")
        info_layout.addWidget(info_1)

        info_2 = QLabel(f"Hàng 2 (VALUES_2): {self.values_2}")
        info_2.setStyleSheet("font-size: 12px; color: #F44336; font-weight: bold;")
        info_layout.addWidget(info_2)

        main_layout.addLayout(info_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("border: none; background-color: #2b2b2b;")

        grid_widget = QWidget()
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setSpacing(8)
        grid_layout.setContentsMargins(10, 10, 10, 10)

        for r in range(2):
            row_label = QLabel(f"Hàng {r + 1}:")
            row_label.setStyleSheet(
                "font-weight: bold; color: #4c8bf5; font-size: 16px;"
            )
            row_label.setFixedWidth(80)
            grid_layout.addWidget(row_label, r, 0)
            for c in range(8):
                cell = QFrame()
                cell.setFixedSize(60, 60)
                cell.setFrameShape(QFrame.StyledPanel)
                cell.setStyleSheet("border-radius: 8px; border: 2px solid #555;")
                replace_c = c + 1
                if c < len(self.row_values.get(r)):
                    val = self.row_values.get(r)[c]
                    if val == 2 and r == 0:
                        cell.setStyleSheet(
                            "background-color: #4CAF50; border-radius: 8px; border: 2px solid #2E7D32;"
                        )
                    elif val == 1 and r == 0:
                        cell.setStyleSheet(
                            "background-color: #F44336; border-radius: 8px; border: 2px solid #C62828;"
                        )
                    elif val == 2 and r == 1:
                        cell.setStyleSheet(
                            "background-color: #4CAF50; border-radius: 8px; border: 2px solid #2E7D32;"
                        )
                    elif val == 1 and r == 1:
                        cell.setStyleSheet(
                            "background-color: #F44336; border-radius: 8px; border: 2px solid #C62828;"
                        )
                else:
                    cell.setStyleSheet(
                        "background-color: #424242; border-radius: 8px; border: 2px solid #555;"
                    )
                if r == 1:
                    replace_c = 8 - c
                    grid_layout.addWidget(cell, r, replace_c)
                else:
                    grid_layout.addWidget(cell, r, c + 1)

        scroll_area.setWidget(grid_widget)
        main_layout.addWidget(scroll_area)

        button_layout = QHBoxLayout()

        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_grid)
        button_layout.addWidget(refresh_btn)

        close_btn = QPushButton("❌ Đóng")
        close_btn.clicked.connect(self.close_window)
        button_layout.addWidget(close_btn)

        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)
        self.center_window()

    def center_window(self):
        screen = QApplication.desktop().screenGeometry()
        size = self.geometry()
        x = (screen.width() - size.width()) // 2
        y = (screen.height() - size.height()) // 2
        self.move(x, y)

    def close_window(self):
        self.hide()
        self.close()

    def update_display(self):
        # self.init_row_values()
        title = self.findChild(QLabel)
        if title:
            title.setText("🔹 Grid Viewer — 2 Hàng 8 Cột")

        info_labels = self.findChildren(QLabel)
        for label in info_labels:
            if "Hàng 1 (VALUES_1):" in label.text():
                label.setText(f"Hàng 1 (VALUES_1): {self.values_1}")
            elif "Hàng 2 (VALUES_2):" in label.text():
                label.setText(f"Hàng 2 (VALUES_2): {self.values_2}")

        self.update_grid_cells()

    def update_grid_cells(self):
        scroll_area = self.findChild(QScrollArea)
        if scroll_area:
            grid_widget = scroll_area.widget()
            if grid_widget:
                grid_layout = grid_widget.layout()
                if grid_layout:
                    for r in range(2):
                        for c in range(8):
                            replace_c = 8 - c
                            if r == 1:
                                item = grid_layout.itemAtPosition(r, replace_c)
                            else:
                                item = grid_layout.itemAtPosition(r, c + 1)
                            if item and item.widget():
                                cell = item.widget()
                                if c < len(self.row_values.get(r)):
                                    val = self.row_values.get(r)[c]
                                    if val == 2 and r == 0:
                                        cell.setStyleSheet(
                                            "background-color: #4CAF50; border-radius: 8px; border: 2px solid #2E7D32;"
                                        )
                                    elif val == 1 and r == 0:
                                        cell.setStyleSheet(
                                            "background-color: #F44336; border-radius: 8px; border: 2px solid #C62828;"
                                        )
                                    elif val == 2 and r == 1:
                                        cell.setStyleSheet(
                                            "background-color: #4CAF50; border-radius: 8px; border: 2px solid #2E7D32;"
                                        )
                                    elif val == 1 and r == 1:
                                        cell.setStyleSheet(
                                            "background-color: #F44336; border-radius: 8px; border: 2px solid #C62828;"
                                        )
                                else:
                                    cell.setStyleSheet(
                                        "background-color: #424242; border-radius: 8px; border: 2px solid #555;"
                                    )

    def refresh_grid(self):
        if hasattr(self.ui, "main") and self.ui.main:
            self.rows = self.ui.main.ROWS
            self.cols = self.ui.main.COL
            self.values_1 = self.ui.main.VALUES_1.copy()
            self.values_2 = self.ui.main.VALUES_2.copy()
            self.update_display()
        self.hide()
        self.update()
        self.show()
        self.raise_()
        self.activateWindow()
