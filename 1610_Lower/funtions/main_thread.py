from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt
import cv2
from .workflow_processor import WorkflowProcessor
from database import workflow_db
import os
import time
import threading
import datetime
import queue
from .sub_result import SubResult
from .custom_logger import logger
from .ui_tools import show_message
from database import history_db
from .tools import save_config
from database import data_db
from .camera_frame import CameraFrame
import random
from .show_gird import GridVisualizer
from ai_processor import AIProcessor

DATA_SAVE = "DATASET"


class MainThread(QThread):
    show_result_signal = pyqtSignal(int, object, bool, str)
    clear_result = pyqtSignal()
    show_message = pyqtSignal(str)
    show_message_row_col = pyqtSignal(int, int)
    update_history_signal = pyqtSignal()
    show_message_result = pyqtSignal(str)
    show_grid_signal = pyqtSignal(int, int, list, list, dict)
    update_grid_signal = pyqtSignal(int, int, list, list, dict)
    close_grid_signal = pyqtSignal()

    def __init__(self, parent, ui):
        QThread.__init__(self, parent)
        self.ui = ui
        parent.hide()
        self.status = False
        self.workflow_db = workflow_db
        self.history_db = history_db
        self.cam_index = 0
        self.index = -1
        self.ROWS = 1
        self.COL = 1
        self.ROW_VALUES = {0: [], 1: []}
        self.VALUES_1 = []
        self.VALUES_2 = []
        self.status_run = "stop"
        self.data_queue = queue.Queue(1)
        self.CHANNELS = self.ui.config["CHANNELS"]
        self.ui.frame_result.setLayout(QHBoxLayout())
        self.random_status = False
        self.stop_view_ng = False
        self.full_ok = False
        self.ai_processor = AIProcessor(self.ui.config.get("MODEL1"), self.ui.config.get("MODEL2"))
        self.init_event()

    def init_channel_camera_display(self):
        self.channel_layout = self.ui.frame_camera.layout()
        self.channel_layout.setSpacing(5)
        self.channel_layout.setContentsMargins(5, 5, 5, 5)
        self.channel_frames = []
        num_channels = len(self.CHANNELS) if self.CHANNELS else 4
        for i in range(num_channels):
            camera_frame = CameraFrame(f"Channel{i+1}")
            self.channel_frames.append(camera_frame)
            self.channel_layout.addWidget(camera_frame)
        self.ui.frame_camera.setLayout(self.channel_layout)
        self.ui.frame_camera.setStyleSheet("background-color: #f0f0f0;")

    def init_event(self):
        self.ui.bn_control.clicked.connect(self.process_virtual)
        self.ui.cb_save_data.stateChanged.connect(self.change_status_save_data)
        self.ui.bn_start.clicked.connect(self.change_status)
        self.ui.bn_reset_history.clicked.connect(self.reset_data_event)
        self.ui.bn_change_waiting_time.clicked.connect(self.change_waiting_time_event)
        self.ui.bn_change_time_send_plc.clicked.connect(self.change_time_send_plc_event)
        self.ui.bn_reset.clicked.connect(self.reset)
        self.ui.bn_save_change_setting_row_col.clicked.connect(self.setting_row_col)
        self.ui.bn_show_gird.clicked.connect(self.show_gird)
        self.ui.cb_random_ng_ok.stateChanged.connect(self.change_random_status_event)
        self.ui.cb_full_ok.stateChanged.connect(self.change_full_ok_event)
        self.ui.cb_stop_view_ng.stateChanged.connect(self.change_stop_view_ng_event)
        self.ui.bn_change_area_detect.clicked.connect(self.change_area_detect_event)

    def get_row_values(self):
        if self.ROWS == 1 and len(self.ROW_VALUES.get(0)) < 8:
            self.ROW_VALUES.update({0: self.VALUES_1 + self.VALUES_2})
        elif self.ROWS == 2 and len(self.ROW_VALUES.get(1)) < 8:
            self.ROW_VALUES.update({1: self.VALUES_2 + self.VALUES_1})
        elif len(self.ROW_VALUES.get(1)) == 8:
            self.ROW_VALUES.update({0: [], 1: []})

    def show_gird(self):
        print("ROW_VALUES", self.ROW_VALUES)
        self.show_grid_signal.emit(
            self.ROWS, self.COL, self.VALUES_1, self.VALUES_2, self.ROW_VALUES
        )

    def update_grid_if_open(self):
        self.update_grid_signal.emit(
            self.ROWS, self.COL, self.VALUES_1, self.VALUES_2, self.ROW_VALUES
        )

    def update_history(self, number_ok, number_ng, reset=False):
        if reset:
            self.history_db.reset_data()
        self.history_db.increase(number_ok, number_ng)
        self.update_history_signal.emit()

    def reset_data_event(self):
        self.history_db.reset_data()
        self.update_history_signal.emit()

    def init_ui_channels(self):
        if self.ui.frame_result.layout():
            while self.ui.frame_result.layout().count():
                child = self.ui.frame_result.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
        self.CHANNELS = self.ui.config["CHANNELS"]
        number_channels = len(self.CHANNELS)
        self.sub_results = []

        self.ui.frame_result.layout().setSpacing(1)
        self.ui.frame_result.layout().setContentsMargins(1, 1, 1, 1)
        if "num_ch" not in self.ui.config:
            self.ui.config["num_ch"] = 4
        if "cb_reverse_ch" not in self.ui.config:
            self.ui.config["cb_reverse_ch"] = False
        if self.ui.config["cb_reverse_ch"]:
            for i in range(self.ui.config["num_ch"]):
                sub_result = SubResult(f"CH{i + 1}", number_channels)
                self.sub_results.append(sub_result)
                self.ui.frame_result.layout().addWidget(sub_result)
        else:
            for i in range(self.ui.config["num_ch"] - 1, -1, -1):
                sub_result = SubResult(f"CH{i + 1}", number_channels)
                self.sub_results.append(sub_result)
                self.ui.frame_result.layout().addWidget(sub_result)

        self.init_channel_camera_display()

    def change_full_ok_event(self):
        self.full_ok = self.ui.cb_full_ok.isChecked()

    def change_random_status_event(self):
        self.random_status = self.ui.cb_random_ng_ok.isChecked()

    def change_stop_view_ng_event(self):
        self.stop_view_ng = self.ui.cb_stop_view_ng.isChecked()

    def change_status_save_data(self):
        if not self.ui.lock:
            if self.ui.cb_save_data.isChecked():
                self.save_data = True
                self.ui.wg_labeled.show()
            else:
                self.save_data = False
                self.ui.wg_labeled.hide()
            self.ui.wg_labeled.hide()

    def init_workflow(self):
        for i in range(len(self.ui.config["CHANNELS"])):
            workflow_name = self.ui.config["CHANNELS"][i][1]
            if workflow_name == "None":
                continue
            if workflow_name not in self.ui.workflow:
                workflow_path = self.workflow_db.get_workflow_path(workflow_name)
                if workflow_path is None or not os.path.exists(workflow_path):
                    show_message("Thất bại", "Không tìm thấy file workflow")
                    return
                workflow = WorkflowProcessor(workflow_path)
                check = workflow.check_workflow()
                if not check:
                    show_message("Thất bại", "Workflow không hợp lệ")
                    return
                if not workflow.init_nodes():
                    show_message("Thất bại", "Không tìm thấy node trong file workflow")
                    return
                self.ui.workflow[workflow_name] = workflow

    def change_waiting_time_event(self):
        if not self.ui.lock:
            try:
                time_waiting = int(self.ui.bt_waiting_time.text())
                self.ui.config["TIME_WAITING"] = time_waiting
                save_config(self.ui.config)
                show_message("Thành công", "Lưu cấu hình thành công")
            except Exception as e:
                print(e)
                self.ui.bt_waiting_time.setText(str(self.ui.config["TIME_WAITING"]))
                show_message("Thất bại", "Giá trị phải là số")
        else:
            self.ui.bt_waiting_time.setText(str(self.ui.config["TIME_WAITING"]))

    def change_time_send_plc_event(self):
        if not self.ui.lock:
            try:
                time_send_plc = int(self.ui.bt_time_send_plc.text())
                self.ui.config["TIME_SEND_PLC"] = time_send_plc
                save_config(self.ui.config)
                show_message("Thành công", "Lưu cấu hình thành công")
            except Exception as e:
                print(e)
                self.ui.bt_time_send_plc.setText(str(self.ui.config["TIME_SEND_PLC"]))
                show_message("Thất bại", "Giá trị phải là số")
        else:
            self.ui.bt_time_send_plc.setText(str(self.ui.config["TIME_SEND_PLC"]))

    def change_area_detect_event(self):
        if not self.ui.lock:
            try:
                area_detect = int(self.ui.bt_area_detect.text())
                self.ui.config["area_detect"] = area_detect
                self.area_detect = area_detect
                save_config(self.ui.config)
                show_message("Thành công", "Lưu cấu hình thành công")
            except Exception as e:
                print(e)
                self.ui.bt_area_detect.setText(str(self.ui.config["area_detect"]))
                show_message("Thất bại", "Giá trị phải là số")
        else:
            self.ui.bt_area_detect.setText(str(self.ui.config["area_detect"]))

    def init(self):
        if "TIME_WAITING" not in self.ui.config:
            self.ui.config["TIME_WAITING"] = 5
        if "TIME_SEND_PLC" not in self.ui.config:
            self.ui.config["TIME_SEND_PLC"] = 0.05
        self.ui.bt_waiting_time.setText(str(self.ui.config["TIME_WAITING"]))
        self.ui.bt_time_send_plc.setText(str(self.ui.config["TIME_SEND_PLC"]))
        if "area_detect" not in self.ui.config:
            self.ui.config["area_detect"] = 50
        self.ui.bt_area_detect.setText(str(self.ui.config["area_detect"]))
        self.init_ui_channels()
        self.DATA_SAVE_DIR = DATA_SAVE
        os.makedirs(self.DATA_SAVE_DIR, exist_ok=True)
        if self.ui.cb_save_data.isChecked():
            self.ui.wg_labeled.show()
            self.save_data = True
        else:
            self.ui.wg_labeled.hide()
            self.save_data = False

        self.update_history_signal.emit()
        self.cam_width = int(self.ui.config["CAMERA"]["WIDTH"])
        self.cam_height = int(self.ui.config["CAMERA"]["HEIGHT"])
        self.area_detect = int(self.ui.config["area_detect"])
        self.top = int(float(self.ui.config["ROI"]["y"]))
        self.left = int(float(self.ui.config["ROI"]["x"]))
        self.width = int(float(self.ui.config["ROI"]["width"]))
        self.height = int(float(self.ui.config["ROI"]["height"]))
        self.ui.cb_random_ng_ok.setChecked(self.random_status)
        self.ui.cb_stop_view_ng.setChecked(self.stop_view_ng)
        self.ui.cb_full_ok.setChecked(self.full_ok)
        self.status = True

    def update_threshold_event(self, index, value):
        self.ui.config["CHANNELS"][index][-1] = value
        save_config(self.ui.config)

    def reset_plc(self):
        if self.ui.plc:
            self.ui.plc.clear()
        self.list_object = []
        while not self.data_queue.empty():
            self.data_queue.get()

    def change_status(self):
        if self.ui.bn_start.text() == "Bắt đầu":
            self.reset_plc()
            self.status_run = "running"
            self.ui.bn_start.setText("Dừng")
        elif self.ui.bn_start.text() == "Dừng":
            self.status_run = "stop"
            self.ui.bn_start.setText("Bắt đầu")

    def receive_plc(self):
        while 1:
            if self.status_run == "running" and self.ui.plc:
                data = self.ui.plc.receive(3)
                if len(data) > 0:
                    current_time = datetime.datetime.now().strftime("%H:%M:%S")
                    self.show_message.emit(
                        "{} : Nhận dữ liệu từ PLC {}".format(current_time, data)
                    )
                if len(data) > 1 and data == b"\x06\x02\x0f":
                    time.sleep(float(self.ui.config["TIME_WAITING"] / 1000))
                    self.data_queue.put(0)
            time.sleep(0.02)

    def process(self, frame, index):
        final_status = True
        results = []
        for i, (roi, workflow, flip, image_path, threshold) in enumerate(self.CHANNELS):
            output, status, message, params = None, True, "Ignore", None
            crop = frame[roi[1] : roi[1] + roi[3], roi[0] : roi[0] + roi[2]].copy()
            if flip == "Horizontal":
                crop = cv2.flip(crop, 1)
            elif flip == "Vertical":
                crop = cv2.flip(crop, 0)
            elif flip == "Both":
                crop = cv2.flip(crop, -1)
            draw_crop = crop.copy()
            status, message, draw_crop = self.ai_processor.predict_image(
                crop, draw_crop, min_area=self.area_detect
            )
            final_status = final_status and status
            results.append(
                {
                    "status": status,
                    "message": message,
                    "draw_crop": draw_crop,
                    "image": crop,
                }
            )
        if final_status:
            final_message = "OK"
        else:
            final_message = "NG"
        return results, final_status, final_message

    def process_result(self, index, final_status, final_message, result):
        data_db.insert_data(int(time.time()), final_status)
        for i in range(len(self.CHANNELS)):
            if not result[i]["status"]:
                try:
                    data_save_dir = self.get_save_path()
                    data_save_dir = os.path.join(data_save_dir, "NG", str(i))
                    os.makedirs(data_save_dir, exist_ok=True)
                    if self.save_data and self.ui.cb_ng.isChecked():
                        cv2.imwrite(
                            os.path.join(
                                data_save_dir, str(time.time()) + "_{}.jpg".format(i)
                            ),
                            result[i]["image"],
                        )
                except:
                    pass
            else:
                if self.save_data and self.ui.cb_ok.isChecked():
                    data_save_dir = self.get_save_path()
                    data_save_dir = os.path.join(data_save_dir, "OK", str(i))
                    os.makedirs(data_save_dir, exist_ok=True)
                    cv2.imwrite(
                        os.path.join(
                            data_save_dir, str(time.time()) + "_{}.jpg".format(i)
                        ),
                        result[i]["image"],
                    )
        if self.random_status:
            final_status = random.choice([True, False])
            final_message = "OK" if final_status else "NG"
            result = [
                {
                    "status": final_status,
                    "message": final_message,
                    "image": result[i]["image"],
                    "draw_crop": result[i]["image"],
                }
                for i in range(len(result))
            ]
        elif self.full_ok:
            final_status = True
            final_message = "OK"
            result = [
                {
                    "status": final_status,
                    "message": final_message,
                    "image": result[i]["image"],
                    "draw_crop": result[i]["image"],
                }
                for i in range(len(result))
            ]
        self.show_result_signal.emit(index, result, final_status, final_message)

        if self.ui.plc:
            value = 2 if final_status else 1

            current_values = self.VALUES_1 if (self.ROWS % 2 == 1) else self.VALUES_2
            other_values = self.VALUES_2 if (self.ROWS % 2 == 1) else self.VALUES_1

            if len(current_values) < 4:
                current_values.append(value)
            else:
                other_values.append(value)
            self.show_message_row_col.emit(self.ROWS, self.COL)

            self.get_row_values()
            self.update_grid_if_open()

            if self.ROWS % 2 == 0:
                self.COL = max(1, self.COL - 1)
            else:
                self.COL = min(9, self.COL + 1)
            if self.stop_view_ng:
                return
            else:
                self.ui.plc.sent_success()
                time.sleep(0.05)

            if len(self.VALUES_1) == 4 and len(self.VALUES_2) == 4:
                self.ui.plc.sent_row(self.ROWS)
                if self.ROWS % 2 == 0:
                    # self.VALUES_2.reverse()
                    # self.VALUES_1.reverse()
                    time.sleep(float(self.ui.config["TIME_SEND_PLC"]))
                    self.ui.plc.sent_value_1(self.VALUES_2)
                    time.sleep(float(self.ui.config["TIME_SEND_PLC"]))
                    self.ui.plc.sent_value_2(self.VALUES_1)
                    # show grid time 2s
                    self.show_grid_signal.emit(
                        self.ROWS,
                        self.COL,
                        self.VALUES_1,
                        self.VALUES_2,
                        self.ROW_VALUES,
                    )
                    time.sleep(3)
                    self.close_grid_signal.emit()
                else:
                    time.sleep(float(self.ui.config["TIME_SEND_PLC"]))
                    self.ui.plc.sent_value_1(self.VALUES_1)
                    time.sleep(float(self.ui.config["TIME_SEND_PLC"]))
                    self.ui.plc.sent_value_2(self.VALUES_2)
                    time.sleep(float(self.ui.config["TIME_SEND_PLC"]))
                self.show_message_result.emit(
                    f"Sent {self.VALUES_1} and {self.VALUES_2}"
                )
                self.VALUES_1.clear()
                self.VALUES_2.clear()
                if self.COL == 9:
                    self.COL = 8
                self.ROWS += 1
                # self.get_row_values()
            if self.ROWS > 2:
                self.ROWS = 1
                self.COL = 1

    def setting_row_col(self):
        row_text = self.ui.bt_setting_row.text()
        col_text = self.ui.bt_setting_col.text()
        if not row_text or not col_text:
            show_message("Thất bại", "Row và Col phải lớn hơn 0 và nhỏ hơn 3 và 9")
            return
        row = int(row_text)
        col = int(col_text)
        if row > 3 or col > 8 or row < 1 or col < 1:
            print(row, col)
            show_message("Thất bại", "Row và Col phải lớn hơn 0 và nhỏ hơn 3 và 9")
            return
        self.ROWS = row
        self.COL = col
        self.VALUES_1.clear()
        self.VALUES_2.clear()

        if self.ROWS % 2 == 1:
            offset = self.COL - 1
        else:
            offset = 9 - self.COL
        offset = max(0, min(8, offset))

        if self.ROWS % 2 == 1:
            if self.COL > 5:
                self.VALUES_2.extend([2] * (self.COL - 5))
                self.VALUES_1.extend([2] * 4)
            elif self.COL > 1:
                self.VALUES_1.extend([2] * (self.COL - 1))
            print(self.VALUES_1)
            print(self.VALUES_2)
        else:
            if offset > 5:
                self.VALUES_1.extend([2] * (offset - 5))
                self.VALUES_2.extend([2] * 4)
            elif offset > 1:
                self.VALUES_2.extend([2] * (offset - 1))
            print(self.VALUES_1)
            print(self.VALUES_2)
        self.get_row_values()
        self.update_grid_if_open()
        if self.COL < 1:
            self.COL = 1
        if self.COL > 9:
            self.COL = 9

    def reset(self):
        self.ROWS = 1
        self.COL = 1
        self.VALUES_1.clear()
        self.VALUES_2.clear()
        self.get_row_values()
        self.update_grid_if_open()

    def process_virtual(self):
        self.index = (self.index + 1) % self.ui.config["num_ch"]
        self.data_queue.put(self.index)

    def get_save_path(self):
        CURDATE = datetime.datetime.now().strftime("%Y_%m_%d")
        data_save_dir = os.path.join(self.DATA_SAVE_DIR, CURDATE)
        os.makedirs(data_save_dir, exist_ok=True)
        return data_save_dir

    def run(self):
        thread = threading.Thread(target=self.receive_plc)
        thread.daemon = True
        thread.start()
        while self.status:
            if not self.data_queue.empty():
                frame = self.ui.camera.read(self.cam_index)
                if frame is None:
                    continue
                frame = frame[
                    self.top : self.top + self.height,
                    self.left : self.left + self.width,
                ]

                index = self.data_queue.get()
                if index == 0:
                    self.clear_result.emit()
                results, final_status, final_message = self.process(frame, index)
                if final_status:
                    self.update_history(1, 0)
                else:
                    self.update_history(0, 1)
                self.process_result(index, final_status, final_message, results)
                if frame is None:
                    self.status = False
                    logger.error("Camera disconnected")
                    continue
            else:
                time.sleep(0.01)
