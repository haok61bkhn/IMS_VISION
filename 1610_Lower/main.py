from PyQt5 import QtWidgets, uic
import sys
from funtions import (
    DeviceUI,
    CameraSettingThread,
    LoginUI,
    MainThread,
    get_old_data,
)
from PyQt5 import QtCore
from PyQt5.QtCore import QPropertyAnimation
import os
import cv2
from PyQt5.QtGui import QImage, QPixmap
from funtions.ui_tools import (
    convert_cv_to_pixmap,
    hide_text_button,
    change_frame_style,
    reset_menu,
    show_message,
)
from database import history_db
from funtions.show_gird import GridVisualizer

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"


class Ui(QtWidgets.QMainWindow):
    def __init__(self):
        super(Ui, self).__init__()
        uic.loadUi("ui/main.ui", self)
        self.config, self.is_full = get_old_data()
        print("config ", self.config)
        self.lock = True
        self.history_db = history_db
        self.menu_frames = [
            self.frame_login,
            self.frame_device,
            self.frame_camera_setting,
            self.frame_main,
        ]
        self.menu_btns = [
            self.bn_login,
            self.bn_device_manager,
            self.bn_camera_setting,
            self.bn_main,
        ]
        self.grid_visualizer = None
        self.workflow = {}
        self.show()
        self.init_ui()

    def init_event(self):
        self.bn_device_manager.clicked.connect(self.show_device_manager)
        self.bn_camera_setting.clicked.connect(self.show_camera_setting)
        self.bn_login.clicked.connect(self.show_login)
        self.bn_main.clicked.connect(self.show_main)
        self.main.show_result_signal.connect(self.show_result)
        self.main.show_message.connect(self.show_message)
        self.main.show_message_row_col.connect(self.show_message_row_col)
        self.main.clear_result.connect(self.clear_result)
        self.main.update_grid_signal.connect(self.update_grid)
        self.main.close_grid_signal.connect(self.close_grid)
        self.main.show_grid_signal.connect(self.show_grid)
        self.main.show_message_result.connect(self.show_message_result)
        self.camera_setting.show_lb_camera_setting.connect(self.show_lb_camera_setting)
        self.toodle.clicked.connect(self.toodle_menu)
        self.main.update_history_signal.connect(self.update_history_ui)
        self.bn_lock.clicked.connect(self.lock_event)

    def close_grid(self):
        if self.grid_visualizer:
            self.grid_visualizer.close()
            self.grid_visualizer = None

    def lock_event(self):
        if not self.lock:
            self.lock = True
            self.bt_password.clear()
            self.bt_password.setEnabled(True)
            self.bn_lock.setText("Unlock")
        else:
            password = self.bt_password.text()
            print("password ", password)
            if password == str(self.config["PASSWORD"]):
                self.lock = False
                self.bt_password.setEnabled(False)
                self.bn_lock.setText("Lock")
            else:
                show_message("Thất bại", "Mật khẩu sai")

    def show_grid(self, rows, col, values_1, values_2, row_values):
        try:
            if self.grid_visualizer:
                self.grid_visualizer.close()
            self.grid_visualizer = GridVisualizer(
                rows, col, values_1, values_2, row_values, self
            )
            self.grid_visualizer.show()
            self.grid_visualizer.raise_()
        except Exception as e:
            print(f"Error showing grid: {e}")
            import traceback

            traceback.print_exc()
            self.show_message.emit(f"Lỗi hiển thị lưới: {str(e)}")

    def update_grid(self, rows, col, values_1, values_2, row_values):
        if self.grid_visualizer and self.grid_visualizer.isVisible():
            self.grid_visualizer.rows = rows
            self.grid_visualizer.cols = col
            self.grid_visualizer.values_1 = values_1.copy()
            self.grid_visualizer.values_2 = values_2.copy()
            self.grid_visualizer.row_values = row_values.copy()
            self.grid_visualizer.update_display()

    def init_ui(self):
        self.bt_password.setEchoMode(QtWidgets.QLineEdit.Password)
        self.stackedWidget.setCurrentWidget(self.page_login)
        self.current_index = 0
        self.show_login()

        self.device_manager = DeviceUI(self.page_device, self)
        self.login_manager = LoginUI(self.page_login, self)
        self.camera_setting = CameraSettingThread(
            self.page_camera_setting,
            self,
        )
        self.main = MainThread(self.page_main, self)
        for frame in [
            self.frame_device,
            self.frame_camera_setting,
            self.frame_main,
        ]:
            frame.hide()
        hide_text_button(self.menu_btns)
        self.init_event()
        self.showMaximized()

    def show_text_button(self):
        self.bn_login.setText("Đăng nhập")
        self.bn_device_manager.setText("Thiết lập thiết bị")
        self.bn_camera_setting.setText("Thiết lập tọa độ")
        self.bn_main.setText("Ngoại quan")

    def set_current_index(self, index):
        self.clear_page()
        self.current_index = index
        reset_menu(self.menu_frames)

    def show_login(self):
        self.set_current_index(0)
        change_frame_style(self.frame_login)
        self.frame_login.setEnabled(False)
        self.stackedWidget.setCurrentWidget(self.page_login)

    def show_device_manager(self):
        self.set_current_index(1)
        change_frame_style(self.frame_device)
        self.frame_device.setEnabled(False)
        if "PLC" in self.config:
            self.device_manager.setup_plc_config(self.config["PLC"], self.is_admin)
        if "CAMERA" in self.config:
            self.device_manager.setup_camera_config(
                self.config["CAMERA"], self.is_admin
            )

        self.stackedWidget.setCurrentWidget(self.page_device)

    def show_camera_setting(self):
        self.set_current_index(3)
        change_frame_style(self.frame_camera_setting)
        self.camera_setting.init()
        self.camera_setting.start()
        self.frame_camera_setting.setEnabled(False)
        self.stackedWidget.setCurrentWidget(self.page_camera_setting)

    def show_main(self):
        self.set_current_index(4)
        change_frame_style(self.frame_main)
        self.main.init()
        self.main.start()
        self.frame_main.setEnabled(False)
        self.stackedWidget.setCurrentWidget(self.page_main)

    def toodle_menu(self):
        max_width = 160
        min_width = 80
        if self.frame_bottom_west.width() == max_width:
            new_width = min_width
            for bn in self.menu_btns:
                bn.setMinimumWidth(min_width)
        else:
            self.show_text_button()
            new_width = max_width
            for bn in self.menu_btns:
                bn.setMinimumWidth(max_width)
        self.animation = QPropertyAnimation(self.frame_bottom_west, b"minimumWidth")
        self.animation.setDuration(250)
        self.animation.setStartValue(self.frame_bottom_west.width())
        self.animation.setEndValue(new_width)
        self.animation.setEasingCurve(QtCore.QEasingCurve.InOutQuart)
        self.animation.start()

    def pause_camera_setting(self):
        self.camera_setting.status = False
        self.camera_setting.wait()
        self.camera_setting.quit()

    def pause_main(self):
        self.main.status = False
        self.main.wait()
        self.main.quit()

    def show_lb_camera_setting(self, frame):
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = QImage(
            frame,
            frame.shape[1],
            frame.shape[0],
            frame.strides[0],
            QImage.Format_RGB888,
        )
        self.lb_cam_testing.setPixmap(QPixmap.fromImage(frame))

    def show_result(self, index, result, final_status, final_message):
        for i in range(len(result)):
            result[i]["pixmap"] = convert_cv_to_pixmap(result[i]["draw_crop"])
        self.main.sub_results[index].set_result(result, final_status, final_message)
        for i in range(len(result)):
            self.main.channel_frames[i].show_result(
                convert_cv_to_pixmap(result[i]["image"]), result[i]["status"]
            )

    def update_history_ui(self):
        self.current_data = self.history_db.get_data()
        self.lb_num_OK.setText(str(self.current_data["number_ok"]))
        self.lb_num_NG.setText(str(self.current_data["number_ng"]))
        self.lb_num_TOTAL.setText(
            str(self.current_data["number_ok"] + self.current_data["number_ng"])
        )

    def clear_result(self):
        for sub_result in self.main.sub_results:
            sub_result.clear_result()

    def clear_page(self):
        if self.current_index == 4:
            self.pause_main()
        if self.current_index == 3:
            self.pause_camera_setting()

    def show_message(self, message):
        self.lb_message.setText(message)

    def show_message_row_col(self, row, col):
        self.lb_message_row_col.setText("Row: {} Col: {}".format(row, col))

    def show_message_result(self, message):
        self.lb_message_result.setText(message)


app = QtWidgets.QApplication(sys.argv)
window = Ui()
app.exec_()
