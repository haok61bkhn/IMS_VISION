from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout, QSizePolicy
from PyQt5.QtGui import QPixmap, QFont, QPainter, QColor
from PyQt5.QtCore import Qt


class CameraFrame(QFrame):
    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.setObjectName("camera_frame")
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(0)
        self.layout.setContentsMargins(8, 8, 8, 8)
        font = QFont("Segoe UI", 13, QFont.Bold)
        self.title_label = QLabel(self)
        self.title_label.setMaximumHeight(32)
        self.title_label.setText(name)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setFont(font)
        self.title_label.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #90caf9, stop:1 #1565c0);"
            "color: #fff;"
            "border-top-left-radius: 8px;"
            "border-top-right-radius: 8px;"
            "padding: 4px 0;"
        )
        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setPixmap(QPixmap("images/no_image.png"))
        self.image_label.setScaledContents(True)
        self.image_label.setMinimumSize(160, 120)
        self.image_label.setStyleSheet(
            "border: 1.5px solid #b0bec5;"
            "background: #eceff1;"
            "border-bottom-left-radius: 8px;"
            "border-bottom-right-radius: 8px;"
        )
        self.image_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.layout.addWidget(self.title_label)
        self.layout.addWidget(self.image_label)
        self.setFrameShape(QFrame.Box)
        self.setLineWidth(0)
        self.setStyleSheet(
            "#camera_frame {"
            "   background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f3f7fa, stop:1 #cddbe4);"
            "   border: 2.5px solid #4d90fe;"
            "   border-radius: 12px;"
            "   padding: 2px;"
            "}"
        )

    def show_result(self, pixmap, status):
        self.image_label.setPixmap(pixmap)
        border_color = "#4caf50" if status else "#e53935"
        self.setStyleSheet(
            f"#camera_frame {{"
            f"   background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f3f7fa, stop:1 #cddbe4);"
            f"   border: 3px solid {border_color};"
            f"   border-radius: 12px;"
            f"   padding: 2px;"
            f"}}"
        )
        self.image_label.setStyleSheet(
            f"border: 2px solid {border_color};"
            f"background: #eceff1;"
            f"border-bottom-left-radius: 8px;"
            f"border-bottom-right-radius: 8px;"
        )
        self.title_label.setStyleSheet(f"color: {border_color};")


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)
    w = CameraFrame("Beautiful Camera")
    w.resize(220, 220)
    w.show()
    sys.exit(app.exec_())
