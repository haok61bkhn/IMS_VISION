from PyQt5.QtWidgets import QMessageBox
from PyQt5 import QtWidgets
from PyQt5.QtGui import QImage, QPixmap
import cv2

def hide_text_button(menu_btns):
    for btn in menu_btns:
        btn.setText("")


def reset_menu(menu_frames):
    default_style = """QPushButton {\n	border: none;\n	background-color: rgba(0,0,0,0);\n}\nQPushButton:hover {\n	background-color: rgb(91,90,90);\n}\nQPushButton:pressed {	\n	background-color: rgba(0,0,0,0);\n}"""
    for frame in menu_frames:
        frame.setEnabled(True)
        frame.setStyleSheet(default_style)


def change_frame_style(qframe):
    qframe.setStyleSheet(
        """
                QFrame {
                    background-color: #66FF66;
                    color: #66FF66;
                  
                    border: none;
                }
                """
    )


def show_message(title, message):
    msg = QMessageBox()
    msg.setWindowTitle(title)
    msg.setText(message)
    if title == "Thất bại":
        msg.setStyleSheet(
            """
                    QMessageBox {
                        background-color: #FFCCCC;
                        color: #FF0000;
                        font-size: 12px;
                        font-family: Arial, sans-serif;
                    }
                    
                    QMessageBox QLabel {
                        color: #FF0000;
                    }
                    
                    QMessageBox QPushButton {
                        background-color: #FF6666;
                        color: #FFFFFF;
                        padding: 5px 10px;
                        border: none;
                    }
                    
                    QMessageBox QPushButton:hover {
                        background-color: #FF5555;
                    }
                """
        )
    elif title == "Thành công":
        msg.setStyleSheet(
            """
                    QMessageBox {
                        background-color: #CCFFCC;
                        color: #006600;
                        font-size: 12px;
                        font-family: Arial, sans-serif;
                    }
                    
                    QMessageBox QLabel {
                        color: #006600;
                    }
                    
                    QMessageBox QPushButton {
                        background-color: #66FF66;
                        color: #FFFFFF;
                        padding: 5px 10px;
                        border: none;
                    }
                    
                    QMessageBox QPushButton:hover {
                        background-color: #55FF55;
                    }
                """
        )

    msg.exec_()


def open_zip_file():
    file_dialog = QtWidgets.QFileDialog()
    zip_file, _ = file_dialog.getOpenFileName(
        None, "Open ZIP File", "", "ZIP Files (*.zip)"
    )
    if zip_file:
        print(f"Selected ZIP file: {zip_file}")
        return zip_file
    else:
        print("No ZIP file selected.")
        return None

def convert_cv_to_pixmap(frame):
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = QImage(
            frame,
            frame.shape[1],
            frame.shape[0],
            frame.strides[0],
            QImage.Format_RGB888,
        )
        return QPixmap.fromImage(frame)