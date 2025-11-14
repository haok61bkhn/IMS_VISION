from PyQt5.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QApplication,
    QSizePolicy,
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFontMetrics


class SubResult(QFrame):
    def __init__(self, sub_result_name, number_channels):
        super().__init__()
        self.sub_result_name = sub_result_name
        self.number_channels = number_channels
        self.image_labels = []
        self.message_labels = []
        self.initUI()
        self.setStyleSheet(
            """
            QFrame {background-color:#f0f0f0; border-radius:5px;}
            QLabel {font-size:12px; color:#333;}
            """
        )

    def initUI(self):
        main_layout = QVBoxLayout(self)
        self.sub_result_name_label = QLabel(self.sub_result_name)
        self.sub_result_name_label.setStyleSheet(
            "font-weight: bold; color: #2c3e50; border: 1px solid #bdc3c7; border-radius: 3px; padding: 2px;"
        )
        self.sub_result_name_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setBold(True)
        self.sub_result_name_label.setFont(font)

        main_layout.addWidget(self.sub_result_name_label)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setSpacing(1)
        main_layout.setContentsMargins(1, 1, 1, 1)

        image_frames = QFrame()
        image_layout = QHBoxLayout(image_frames)
        image_layout.setSpacing(1)
        image_layout.setContentsMargins(1, 1, 1, 1)

        for i in range(self.number_channels):
            image_frame = QFrame()
            frame_layout = QVBoxLayout(image_frame)
            frame_layout.setSpacing(1)
            frame_layout.setContentsMargins(1, 1, 1, 1)
            label_image = QLabel()
            # label_image.setMinimumSize(150, 80)
            label_image.setScaledContents(True)
            label_image.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

            # label_image.setFixedSize(380, 100)
            label_image.setPixmap(
                QPixmap("images/no_image.png").scaled(
                    150, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
            label_image.setAlignment(Qt.AlignCenter)

            message_label = QLabel("")
            message_label.setAlignment(Qt.AlignCenter)
            message_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
            message_label.setFixedWidth(180)
            message_label.setWordWrap(True)

            frame_layout.addWidget(label_image)
            frame_layout.addWidget(message_label)
            image_layout.addWidget(image_frame)
            image_layout.setAlignment(Qt.AlignCenter)
            self.image_labels.append(label_image)
            self.message_labels.append(message_label)

        result_frame = QFrame()
        result_layout = QHBoxLayout(result_frame)
        result_layout.setSpacing(1)
        result_layout.setContentsMargins(1, 1, 1, 1)

        self.final_result_label = QLabel("OK")
        self.final_result_label.hide()
        self.result_text = QLabel("OK")
        self.result_text.setAlignment(Qt.AlignCenter)

        result_layout.addWidget(self.final_result_label)
        result_layout.addWidget(self.result_text)

        main_layout.addWidget(image_frames)
        main_layout.addWidget(result_frame)

    def show_image(self, channel, pixmap):
        if 0 <= channel < self.number_channels:
            self.image_labels[channel].setPixmap(pixmap)
            self.image_labels[channel].setAlignment(Qt.AlignCenter)

    def set_result(self, result, final_status, final_message):
        final_color = "green" if final_status else "red"

        for i, res in enumerate(result):
            color = "green" if res["status"] else "red"
            self.image_labels[i].setStyleSheet(f"border: 5px solid {color};")
            if not res["status"]:
                self.image_labels[i].setStyleSheet(
                    f"border: 5px solid red; background-color: rgba(255, 0, 0, 0.3);"
                )
                self.message_labels[i].setText(res["message"])

        self.final_result_label.setText("OK" if final_status else "NG")
        self.final_result_label.setStyleSheet(f"border: 5px solid {final_color};")
        self.result_text.setStyleSheet(f"border: 5px solid {final_color};")
        self.result_text.setText(final_message)

        for i in range(len(result)):
            self.show_image(i, result[i]["pixmap"])
        if not final_status:
            self.final_result_label.setStyleSheet(
                f"border: 5px solid red; background-color: rgba(255, 0, 0, 0.3);"
            )
            self.result_text.setStyleSheet(
                f"border: 5px solid red; background-color: rgba(255, 0, 0, 0.3);"
            )
            self.sub_result_name_label.setStyleSheet(
                f"border: 5px solid red; background-color: rgba(255, 0, 0, 0.3);"
            )
        else:
            self.final_result_label.setStyleSheet(
                f"border: 5px solid green; background-color: rgba(0, 255, 0, 0.3);"
            )
            self.result_text.setStyleSheet(
                f"border: 5px solid green; background-color: rgba(0, 255, 0, 0.3);"
            )
            self.sub_result_name_label.setStyleSheet(
                f"border: 5px solid green; background-color: rgba(0, 255, 0, 0.3);"
            )

    def clear_result(self):
        for i in range(self.number_channels):
            self.show_image(i, QPixmap("images/no_image.png"))
            self.message_labels[i].setText("")
        self.final_result_label.clear()
        self.final_result_label.setStyleSheet("border: 2px solid gray;")
        self.result_text.clear()
        self.result_text.setStyleSheet("border: 2px solid gray;")
        for i in range(self.number_channels):
            self.image_labels[i].setStyleSheet("border: 2px solid gray;")
        self.sub_result_name_label.setStyleSheet("border: 2px solid gray;")


if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)
    window = SubResult("Test", 2)
    window.show()
    window.set_result(
        {
            "status": [True, False],
            "message": "ERROR",
            "images": ["/home/haobk/Desktop/Mydata/AI_TEMPLATE_IMS/images/test.jpg"]
            * 2,
            "scores": [0.95, 0.45],
        }
    )
    sys.exit(app.exec_())
