from PyQt5.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QWidget,
    QSlider,
    QHBoxLayout,
    QPushButton,
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from .ui_tools import convert_cv_to_pixmap


class LabelTemplate(QWidget):
    thresholdChanged = pyqtSignal(int, float)
    remove_template = pyqtSignal(int, int)

    def __init__(self, index, cv_images, threshold):
        super().__init__()
        self.index = index
        self.cv_images = cv_images
        self.current_image_index = 0

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.label_name = QLabel(f"{self.current_image_index + 1}/{len(cv_images)}")
        self.label_name.setMaximumHeight(15)
        self.label_name.setAlignment(Qt.AlignCenter)
        self.label_name.setStyleSheet(
            "border-radius: 5px; background-color: rgba(0, 0, 0, 0.5); color: white; padding: 0; margin: 0;"
        )

        self.label_image = QLabel()
        self.label_image.setScaledContents(True)
        self.label_image.setContentsMargins(0, 0, 0, 0)
        self.update_image()
        self.label_image.setAlignment(Qt.AlignCenter)

        navigation_layout = QHBoxLayout()
        self.prev_button = QPushButton("<")
        self.prev_button.clicked.connect(self.show_prev_image)
        self.prev_button.setFixedSize(20, 20)
        self.prev_button.setFont(QFont("Arial", 8))
        self.next_button = QPushButton(">")
        self.next_button.clicked.connect(self.show_next_image)
        self.next_button.setFixedSize(20, 20)
        self.next_button.setFont(QFont("Arial", 8))
        self.remove_button = QPushButton("x")
        self.remove_button.clicked.connect(self.delete_image)
        self.remove_button.setFixedSize(20, 20)
        self.remove_button.setFont(QFont("Arial", 8))
        navigation_layout.addWidget(self.prev_button)
        navigation_layout.addWidget(self.next_button)
        navigation_layout.addWidget(self.remove_button)

        slider_layout = QHBoxLayout()
        slider_layout.setContentsMargins(0, 0, 0, 0)
        slider_layout.setSpacing(0)

        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(0, 100)
        self.threshold_slider.setValue(int(threshold * 100))
        self.threshold_slider.valueChanged.connect(self.on_threshold_changed)
        self.threshold_slider.setContentsMargins(0, 0, 0, 0)

        self.value_label = QLabel(f"{threshold:.2f}")
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setMinimumWidth(30)
        self.value_label.setContentsMargins(0, 0, 0, 0)

        slider_layout.addWidget(self.threshold_slider)
        slider_layout.addWidget(self.value_label)

        layout.addWidget(self.label_name)
        layout.addWidget(self.label_image)
        layout.addLayout(navigation_layout)
        layout.addLayout(slider_layout)

        self.setLayout(layout)
        self.setContentsMargins(0, 0, 0, 0)

    def on_threshold_changed(self, value):
        threshold = value / 100.0
        self.value_label.setText(f"{threshold:.2f}")
        self.thresholdChanged.emit(self.index, threshold)

    def update_image(self):
        pixmap = convert_cv_to_pixmap(self.cv_images[self.current_image_index])
        self.label_image.setPixmap(pixmap)
        self.label_name.setText(f"{self.index}   :   {self.current_image_index + 1}/{len(self.cv_images)}")

    def show_next_image(self):
        if self.current_image_index < len(self.cv_images) - 1:
            self.current_image_index += 1
            self.update_image()

    def show_prev_image(self):
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.update_image()

    def delete_image(self):
        print(f"Deleting image at index {self.current_image_index}")
        self.remove_template.emit(self.index, self.current_image_index)
