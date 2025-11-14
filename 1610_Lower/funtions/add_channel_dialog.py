from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QComboBox,
    QGroupBox,
    QFormLayout,
    QSpacerItem,
    QSizePolicy,
    QButtonGroup,
    QRadioButton,
    QLineEdit,
)
from PyQt5.QtGui import QPixmap, QImage, QCursor, QIcon
from PyQt5.QtCore import Qt, QSize, pyqtSignal
import cv2
from .ui_tools import show_message


class AddChannelDialog(QDialog):
    submit_result_signal = pyqtSignal(dict)

    def __init__(self, image, workflows, current_value=None, parent=None):
        super().__init__(parent)
        self.current_value = current_value
        self.original_image = image.copy()
        self.image = image
        self.workflows = workflows
        self.max_width = 1300
        self.max_height = 700
        self.max_height_image = self.image.shape[0]
        self.max_width_image = self.image.shape[1]
        self.setWindowTitle("Add Channel")
        self.sliders = {}
        self.textboxes = {}
        self.setWindowState(Qt.WindowFullScreen)
        self.initUI()
        if self.current_value is not None:
            self.update_value(self.current_value)

    def showEvent(self, event):
        super().showEvent(event)
        # Ensure dialog opens in true full-screen on all window managers
        self.showFullScreen()

    def update_value(self, value):
        [x, y, w, h], workflow, flip_mode = value[:-2]
        self.sliders["x"].setValue(x)
        self.sliders["y"].setValue(y)
        self.sliders["width"].setValue(w)
        self.sliders["height"].setValue(h)
        self.workflowCombo.setCurrentText(workflow)
        for button in self.flipButtonGroup.buttons():
            if button.text() == flip_mode:
                button.setChecked(True)
                break

    def initUI(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)  # Add spacing between main sections
        main_layout.setContentsMargins(10, 10, 10, 10)  # Add margins

        image_group = QGroupBox("Image Preview")
        image_layout = QHBoxLayout()
        image_layout.setSpacing(10)  # Add spacing between image and preview
        self.imageLabel = QLabel()
        self.imageLabel.setFixedSize(self.max_width, self.max_height)
        self.imageLabel.setStyleSheet("border: 3px solid #999; background-color: #f8f8f8;")
        self.imageLabel.setAlignment(Qt.AlignCenter)
        self.previewLabel = QLabel("Preview")
        self.previewLabel.setFixedSize(400, 400)  # Increased from 200x200
        self.previewLabel.setStyleSheet("border: 3px solid #999; background-color: #f8f8f8;")
        self.previewLabel.setAlignment(Qt.AlignCenter)
        image_layout.addWidget(self.imageLabel)
        image_layout.addWidget(self.previewLabel)
        image_group.setLayout(image_layout)
        main_layout.addWidget(image_group)

        control_group = QGroupBox("Controls")
        control_layout = QHBoxLayout()
        control_layout.setSpacing(10)  # Add spacing between slider and option sections

        slider_layout = QFormLayout()
        slider_layout.setSpacing(10)  # Add more spacing between rows
        for name in ["x", "y", "width", "height"]:
            slider = QSlider(Qt.Horizontal)
            slider.setRange(
                0,
                (
                    self.max_width_image
                    if name in ["x", "width"]
                    else self.max_height_image
                ),
            )
            slider.valueChanged.connect(
                lambda value, n=name: self.onSliderChange(n, value)
            )
            slider.setCursor(QCursor(Qt.PointingHandCursor))
            slider.setMinimumHeight(30)  # Make slider taller
            self.sliders[name] = slider

            textbox = QLineEdit("0")
            textbox.setMaximumWidth(80)  # Increased from 50
            textbox.setMinimumHeight(30)  # Make textbox taller
            textbox.setFont(textbox.font())  # Keep default font but ensure it's readable
            textbox.textChanged.connect(
                lambda text, n=name: self.onTextboxChange(n, text)
            )
            self.textboxes[name] = textbox

            slider_widget = QHBoxLayout()
            slider_widget.addWidget(slider)
            slider_widget.addWidget(textbox)

            label = QLabel(name.capitalize())
            label.setMinimumHeight(30)  # Make label taller
            slider_layout.addRow(label, slider_widget)
        control_layout.addLayout(slider_layout)

        option_layout = QVBoxLayout()
        flip_group = QGroupBox("Flip")
        flip_layout = QHBoxLayout()
        flip_layout.setSpacing(5)  # Add spacing between buttons
        self.flipButtonGroup = QButtonGroup()
        flip_options = [
            ("None", ":/icons/none.png"),
            ("Horizontal", ":/icons/horizontal.png"),
            ("Vertical", ":/icons/vertical.png"),
            ("Both", ":/icons/both.png"),
        ]
        for i, (flip_option, icon_path) in enumerate(flip_options):
            radio = QRadioButton(flip_option)
            radio.setIcon(QIcon(icon_path))
            radio.setIconSize(QSize(32, 32))  # Increased icon size
            radio.setMinimumHeight(40)  # Make buttons taller
            radio.setMinimumWidth(100)  # Make buttons wider
            self.flipButtonGroup.addButton(radio)
            flip_layout.addWidget(radio)
            if i == 0:
                radio.setChecked(True)
        self.flipButtonGroup.buttonClicked.connect(self.updateImage)
        flip_group.setLayout(flip_layout)
        option_layout.addWidget(flip_group)

        workflow_group = QGroupBox("Workflow")
        workflow_layout = QHBoxLayout()
        self.workflowCombo = QComboBox()
        self.workflowCombo.addItems(self.workflows)
        self.workflowCombo.setMinimumHeight(40)  # Make combo box taller
        self.workflowCombo.setMinimumWidth(200)  # Make combo box wider
        workflow_layout.addWidget(self.workflowCombo)
        workflow_group.setLayout(workflow_layout)
        option_layout.addWidget(workflow_group)

        control_layout.addLayout(option_layout)
        control_group.setLayout(control_layout)
        main_layout.addWidget(control_group)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)  # Add spacing between buttons
        self.acceptButton = QPushButton("Accept")
        self.acceptButton.clicked.connect(self.accept)
        self.acceptButton.setCursor(QCursor(Qt.PointingHandCursor))
        self.acceptButton.clicked.connect(self.submitResults)
        self.acceptButton.setMinimumHeight(50)  # Make buttons taller
        self.acceptButton.setMinimumWidth(120)  # Make buttons wider
        self.cancelButton = QPushButton("Cancel")
        self.cancelButton.clicked.connect(self.reject)
        self.cancelButton.setCursor(QCursor(Qt.PointingHandCursor))
        self.cancelButton.setMinimumHeight(50)  # Make buttons taller
        self.cancelButton.setMinimumWidth(120)  # Make buttons wider
        button_layout.addWidget(self.acceptButton)
        button_layout.addWidget(self.cancelButton)

        main_layout.addLayout(button_layout)
        main_layout.addItem(
            QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        self.setLayout(main_layout)
        self.updateImage()
        self.setStyleSheet(self.getStyleSheet())

    def onTextboxChange(self, name, text):
        try:
            value = int(text)
            self.sliders[name].setValue(value)
        except ValueError:
            pass

    def onSliderChange(self, name, value):
        self.textboxes[name].setText(str(value))
        self.updateImage()

    def updateImage(self):
        x, y = self.sliders["x"].value(), self.sliders["y"].value()
        w, h = self.sliders["width"].value(), self.sliders["height"].value()
        flip_mode = (
            self.flipButtonGroup.checkedButton().text()
            if self.flipButtonGroup.checkedButton()
            else "None"
        )

        img = self.image.copy()
        cropped = img[y : y + h, x : x + w].copy()

        if flip_mode == "Horizontal":
            cropped = cv2.flip(cropped, 1)
        elif flip_mode == "Vertical":
            cropped = cv2.flip(cropped, 0)
        elif flip_mode == "Both":
            cropped = cv2.flip(cropped, -1)

        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        self.imageLabel.setPixmap(self.cvImageToQPixmap(img, self.imageLabel.size()))
        if cropped is not None and cropped.shape[0] > 0 and cropped.shape[1] > 0:
            self.previewLabel.setPixmap(
                self.cvImageToQPixmap(cropped.copy(), self.previewLabel.size())
            )

    def cvImageToQPixmap(self, cv_img, target_size):
        height, width, channel = cv_img.shape
        bytesPerLine = 3 * width
        qImg = QImage(
            cv_img.data.tobytes(), width, height, bytesPerLine, QImage.Format_RGB888
        ).rgbSwapped()
        pixmap = QPixmap.fromImage(qImg)
        return pixmap.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def submitResults(self):
        width = self.sliders["width"].value()
        height = self.sliders["height"].value()
        workflow = self.workflowCombo.currentText()
        if width * height == 0:
            show_message("Thất bại", "Vui lòng nhập đầy đủ thông tin")
            return

        width = min(width, self.max_width_image - self.sliders["x"].value() - 1)
        height = min(height, self.max_height_image - self.sliders["y"].value() - 1)
        cropped = self.original_image[
            self.sliders["y"].value() : self.sliders["y"].value() + height,
            self.sliders["x"].value() : self.sliders["x"].value() + width,
        ]
        self.submit_result_signal.emit(
            {
                "x": self.sliders["x"].value(),
                "y": self.sliders["y"].value(),
                "width": width,
                "height": height,
                "flip": (
                    self.flipButtonGroup.checkedButton().text()
                    if self.flipButtonGroup.checkedButton()
                    else "None"
                ),
                "workflow": workflow,
                "cropped": cropped,
            }
        )

    def getStyleSheet(self):
        return """
            QDialog { 
                background-color: #f5f5f5; 
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel { 
                font-size: 16px; 
                color: #333; 
                font-weight: 500;
            }
            QPushButton {
                background-color: #4CAF50; 
                color: white; 
                border: none;
                padding: 12px 24px; 
                font-size: 16px; 
                font-weight: 600;
                border-radius: 6px;
                min-height: 20px;
            }
            QPushButton:hover { 
                background-color: #45a049; 
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QSlider::groove:horizontal {
                border: 2px solid #999999; 
                height: 12px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #B1B1B1, stop:1 #c4c4c4);
                margin: 4px 0;
                border-radius: 6px;
            }
            QSlider::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4CAF50, stop:1 #45a049);
                border: 2px solid #2e7d32; 
                width: 24px; 
                margin: -6px 0; 
                border-radius: 12px;
            }
            QSlider::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #66bb6a, stop:1 #4CAF50);
            }
            QComboBox {
                border: 2px solid #999; 
                border-radius: 6px; 
                padding: 8px 12px; 
                min-width: 8em;
                font-size: 14px;
            }
            QComboBox:hover {
                border-color: #4CAF50;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                width: 12px;
                height: 12px;
            }
            QComboBox QAbstractItemView {
                border: 2px solid #ced4da;
                border-radius: 8px;
                background-color: white;
                selection-background-color: #4CAF50;
                selection-color: white;
            }
            QComboBox QAbstractItemView::item {
                padding: 8px 12px;
                background-color: white;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #4CAF50;
                color: white;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #e8f5e8;
            }
            QLineEdit {
                border: 2px solid #999;
                border-radius: 4px;
                padding: 6px 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #4CAF50;
            }
            QRadioButton {
                spacing: 8px; 
                padding: 8px 12px; 
                border-radius: 6px;
                font-size: 14px;
                font-weight: 500;
            }
            QRadioButton:hover {
                background-color: #e8f5e8;
            }
            QRadioButton:checked {
                background-color: #e8f5e8;
                border: 2px solid #4CAF50;
                color: #2e7d32;
            }
            QRadioButton::indicator {
                width: 18px; 
                height: 18px;
                border-radius: 9px;
                border: 2px solid #999;
            }
            QRadioButton::indicator:checked {
                background-color: #4CAF50;
                border-color: #2e7d32;
            }
            QGroupBox {
                background-color: #ffffff; 
                border: 2px solid #cccccc;
                border-radius: 8px; 
                margin-top: 15px; 
                padding-top: 15px;
                font-size: 16px;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin; 
                subcontrol-position: top center;
                padding: 0 8px; 
                background-color: #f5f5f5;
                color: #333;
            }
        """
