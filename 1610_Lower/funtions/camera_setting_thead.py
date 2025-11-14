from PyQt5.QtCore import QThread
from PyQt5.QtGui import QStandardItem, QStandardItemModel
from PyQt5.QtWidgets import QAbstractItemView
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QMessageBox
from database import workflow_db
import os
import cv2
from .tools import get_point, save_config
from .ui_tools import show_message
from PyQt5.QtCore import pyqtSignal
from .add_channel_dialog import AddChannelDialog

data_template = "DATA_TEMPLATE"
os.makedirs(data_template, exist_ok=True)

STEP = 100


class CameraSettingThread(QThread):
    show_lb_camera_setting = pyqtSignal(object)

    def __init__(self, parent, ui):
        QThread.__init__(self, parent)
        self.ui = ui
        self.workflow_db = workflow_db
        parent.hide()
        self.first_init()
        self.init_event()

    def first_init(self):
        self.status = False
        self.roi_maps = {
            self.ui.sl_left: self.ui.bt_left,
            self.ui.sl_top: self.ui.bt_top,
            self.ui.sl_width: self.ui.bt_width,
            self.ui.sl_height: self.ui.bt_height,
        }
        self.ui.bn_add_channel.setEnabled(False)
        self.index_camera = 1
        self.data_test = None
        self.reverse_roi_maps = {y: x for x, y in self.roi_maps.items()}
        self.cam_width = 0
        self.cam_height = 0
        self.is_save_roi = False

        self.model_titles = ["ROI", "Workflow", "Flip"]
        self.table_model = QStandardItemModel()
        self.table_model.setHorizontalHeaderLabels(self.model_titles)
        self.ui.tb_channels.setModel(self.table_model)
        self.ui.tb_channels.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ui.tb_channels.setSelectionMode(QAbstractItemView.SingleSelection)
        self.ui.tb_channels.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ui.tb_channels.horizontalHeader().setStretchLastSection(True)
        self.ui.tb_channels.selectionModel().selectionChanged.connect(
            self.row_selection_changed
        )
        self.ui.bn_remove_channel.hide()
        self.ui.bn_edit_channel.hide()

    def init_table(self):
        channels = self.get_CHANNELS()
        self.table_model.setRowCount(len(channels))
        for row, (roi, workflow, flip, _, _) in enumerate(channels):
            for col, value in enumerate([roi, workflow, flip]):
                item = QStandardItem(str(value))
                item.setData(str(value), role=Qt.DisplayRole)
                self.table_model.setItem(row, col, item)

    def init_event(self):
        for sl in self.roi_maps:
            sl.valueChanged.connect(self.sl_changed)
        for bn in self.roi_maps.values():
            bn.editingFinished.connect(self.bn_changed)
        self.ui.bt_finish_config.clicked.connect(self.finish_testing)
        self.ui.bn_add_channel.clicked.connect(self.add_channel)
        self.ui.bn_save_roi.clicked.connect(self.save_roi)
        self.ui.bn_remove_channel.clicked.connect(self.remove_channel_event)
        self.ui.bn_edit_channel.clicked.connect(self.edit_channel_event)
        self.ui.bn_capture_image.clicked.connect(self.capture_image)

    def set_value_bn(self, bn, value):
        bn.setText(str(int(value)))

    def set_value_sl(self, sl, value):
        sl.setValue(int(value) * STEP)

    def check_pos(self):
        x = int(self.ui.bt_left.text())
        y = int(self.ui.bt_top.text())
        w = int(self.ui.bt_width.text())
        h = int(self.ui.bt_height.text())
        if x + w > self.cam_width:
            self.set_value_sl(self.ui.sl_width, self.cam_width - x)
            self.set_value_bn(self.ui.bt_width, self.cam_width - x)
        if y + h > self.cam_height:
            self.set_value_sl(self.ui.sl_height, self.cam_height - y)
            self.set_value_bn(self.ui.bt_height, self.cam_height - y)

    def bn_changed(self):
        bn = self.sender()
        sl = self.reverse_roi_maps[bn]
        self.set_value_sl(sl, int(bn.text()))
        self.check_pos()

    def sl_changed(self):
        sl = self.sender()
        bn = self.roi_maps[sl]
        self.set_value_bn(bn, sl.value() // STEP)
        self.check_pos()

    def enable_all(self):
        for sl in self.roi_maps:
            sl.setEnabled(True)

    def disable_all(self):
        for sl in self.roi_maps:
            sl.setEnabled(False)

    def disable_roi(self):
        for sl in self.roi_maps:
            sl.setEnabled(False)
        for bn in self.reverse_roi_maps:
            bn.setEnabled(False)
    
    def capture_image(self):
        frame = self.ui.camera.read(self.index_camera)
        if frame is None:
            show_message("Thất bại","Không thể capture ảnh")
            return
        self.captured_images[self.index_camera] = frame
        show_message("Thành công","Đã capture ảnh thành công")

    def init(self):
        self.cam_width = self.ui.camera.camera_width
        self.cam_height = self.ui.camera.camera_height
        self.ui.sl_left.setRange(0, STEP * self.cam_width)
        self.ui.sl_left.setSliderDown(True)
        self.ui.sl_left.setTracking(True)
        self.ui.sl_top.setRange(0, STEP * self.cam_height)
        self.ui.sl_top.setSliderDown(True)
        self.ui.sl_top.setTracking(True)
        self.ui.sl_width.setRange(0, STEP * self.cam_width)
        self.ui.sl_width.setSliderDown(True)
        self.ui.sl_width.setTracking(True)
        self.ui.sl_height.setRange(0, STEP * self.cam_height)
        self.ui.sl_height.setSliderDown(True)
        self.ui.sl_height.setTracking(True)

        self.ui.bt_left.setText("0")
        self.ui.bt_top.setText("0")
        self.ui.bt_width.setText(str(self.cam_width))
        self.ui.bt_height.setText(str(self.cam_height))
        self.captured_images = {}
        
        self.ui.cb_num_ch.clear()
        for i in range(1, 5):
            self.ui.cb_num_ch.addItem(str(i))

        if not self.ui.is_admin:
            self.ui.frame_main.show()

        if "ROI" in self.ui.config:
            if "x" in self.ui.config["ROI"]:
                left = int(self.ui.config["ROI"]["x"]) * STEP
                self.ui.bt_left.setText(str(left // STEP))
                self.ui.sl_left.setValue(left)
            if "y" in self.ui.config["ROI"]:
                right = int(self.ui.config["ROI"]["y"]) * STEP
                self.ui.bt_top.setText(str(right // STEP))
                self.ui.sl_top.setValue(right)
            if "width" in self.ui.config["ROI"]:
                width = int(self.ui.config["ROI"]["width"]) * STEP
                self.ui.bt_width.setText(str(width // STEP))
                self.ui.sl_width.setValue(width)
            if "height" in self.ui.config["ROI"]:
                height = int(self.ui.config["ROI"]["height"]) * STEP
                self.ui.bt_height.setText(str(height // STEP))
                self.ui.sl_height.setValue(height)
            if "num_ch" in self.ui.config:
                self.ui.cb_num_ch.setCurrentText(str(self.ui.config["num_ch"]))
            else:
                self.ui.cb_num_ch.setCurrentText("4")
            if "cb_reverse_ch" in self.ui.config:
                self.ui.cb_reverse_ch.setChecked(self.ui.config["cb_reverse_ch"])
            else:
                self.ui.cb_reverse_ch.setChecked(True)
        self.status = True

    def add_channel(self):
        value = None
        try:
            index = self.ui.tb_channels.selectionModel().selectedRows()[0].row()
            value = self.ui.config["CHANNELS"][index]
        except:
            pass

        all_workflows =["None"] + [
            workflow[0] for workflow in self.workflow_db.get_all_workflows()
        ]
        if self.index_camera in self.captured_images:
            frame = self.captured_images[self.index_camera].copy()
        else:
            frame = self.ui.camera.read(self.index_camera)

        crop = frame[self.y : self.y + self.h, self.x : self.x + self.w]
        add_channel_dialog = AddChannelDialog(crop, all_workflows, value)
        add_channel_dialog.submit_result_signal.connect(self.add_new_channel_event)
        add_channel_dialog.exec_()

   

    def row_selection_changed(self):
        index = self.ui.tb_channels.selectionModel().selectedRows()
        if len(index) > 0:
            self.ui.bn_edit_channel.show()
            self.ui.bn_remove_channel.show()
        else:
            self.ui.bn_edit_channel.hide()
            self.ui.bn_remove_channel.hide()

    def add_new_channel_event(self, results):
        index = self.table_model.rowCount()
        self.table_model.insertRow(index)
        roi = [
            results["x"],
            results["y"],
            results["width"],
            results["height"],
        ]
        self.table_model.setItem(index, 0, QStandardItem(str(roi)))
        self.table_model.setItem(index, 1, QStandardItem(results["workflow"]))
        self.table_model.setItem(index, 2, QStandardItem(results["flip"]))
        cropped = results["cropped"]
        image_path = f"{data_template}/{index}_{0}.png"
        cv2.imwrite(image_path, cropped)
        self.ui.config["CHANNELS"].append(
            [roi, results["workflow"], results["flip"], [image_path], 0.5]
        )



    def edit_new_channel_event(self, results):
        roi = [
            results["x"],
            results["y"],
            results["width"],
            results["height"],
        ]
        index = self.ui.tb_channels.selectionModel().selectedRows()[0].row()
        cropped = results["cropped"]
        image_path = f"{data_template}/{index}.png"
        cv2.imwrite(image_path, cropped)
        self.table_model.setItem(index, 0, QStandardItem(str(roi)))
        self.table_model.setItem(index, 1, QStandardItem(results["workflow"]))
        self.table_model.setItem(index, 2, QStandardItem(results["flip"]))
        old_threshold = self.ui.config["CHANNELS"][index][4]
        self.ui.config["CHANNELS"][index] = [
            roi,
            results["workflow"],
            results["flip"],
            [image_path],
            old_threshold,
        ]

    def remove_channel_event(self):
        index = self.ui.tb_channels.selectionModel().selectedRows()[0].row()
        if index < 0 or index >= self.table_model.rowCount():
            return
        reply = QMessageBox.question(
            self.ui,
            "Xác nhận",
            "Bạn có muốn xóa channel này không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.table_model.removeRow(index)
            del self.ui.config["CHANNELS"][index]
            show_message("Thành công", "Xóa channel thành công")

    def edit_channel_event(self):
        index = self.ui.tb_channels.selectionModel().selectedRows()[0].row()
        if index < 0 or index >= self.table_model.rowCount():
            return
        all_workflows = ["None"] + [
            workflow[0] for workflow in self.workflow_db.get_all_workflows()
        ]
        if self.index_camera in self.captured_images:
            frame = self.captured_images[self.index_camera].copy()
        else:
            frame = self.ui.camera.read(self.index_camera)
        crop = frame[self.y : self.y + self.h, self.x : self.x + self.w]
        chanel_value = self.ui.config["CHANNELS"][index]
        edit_channel_dialog = AddChannelDialog(crop, all_workflows, chanel_value)
        edit_channel_dialog.submit_result_signal.connect(self.edit_new_channel_event)
        edit_channel_dialog.exec_()

    def get_CHANNELS(self):
        if "CHANNELS" not in self.ui.config or self.ui.config["CHANNELS"] is None:
            self.ui.config["CHANNELS"] = []
        return self.ui.config["CHANNELS"]

    def run(self):
        while self.status:
            frame = self.ui.camera.read(self.index_camera)
            if frame is None:
                self.status = False
                continue
            if not self.is_save_roi:
                p_x, p_y = get_point(self.ui.bt_left, self.ui.bt_top)
                p_w, p_h = get_point(self.ui.bt_width, self.ui.bt_height)
                if (
                    p_x is not None
                    and p_y is not None
                    and p_w is not None
                    and p_h is not None
                ):
                    cv2.rectangle(
                        frame, (p_x, p_y), (p_x + p_w, p_y + p_h), (0, 0, 255), 2
                    )
                self.show_lb_camera_setting.emit(frame)
            else:
                crop = frame[self.y : self.y + self.h, self.x : self.x + self.w]
                CHANNELS = self.get_CHANNELS()
                for i, (roi, workflow, flip, image_path, threshold) in enumerate(
                    CHANNELS
                ):
                    cv2.rectangle(
                        crop,
                        (roi[0], roi[1]),
                        (roi[0] + roi[2], roi[1] + roi[3]),
                        (0, 0, 255),
                        1,
                    )
                    cv2.putText(
                        crop,
                        f"{i}",
                        (roi[0], max(roi[1]-10,10)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 0, 255),
                        1,
                    )
                   

                self.show_lb_camera_setting.emit(crop)

    def save_roi(self):
        self.is_save_roi = True
        self.x = int(self.ui.bt_left.text())
        self.y = int(self.ui.bt_top.text())
        self.w = int(self.ui.bt_width.text())
        self.h = int(self.ui.bt_height.text())
        for element in [
            self.ui.sl_left,
            self.ui.sl_top,
            self.ui.sl_width,
            self.ui.sl_height,
            self.ui.bt_left,
            self.ui.bt_top,
            self.ui.bt_width,
            self.ui.bt_height,
            self.ui.bn_save_roi,
        ]:
            element.setEnabled(False)
        self.ui.bn_add_channel.setEnabled(True)
        self.ui.cb_num_ch.setEnabled(False)
        self.save_config()
        self.init_table()

    def save_config(self,is_info=True):
        x = self.ui.bt_left.text()
        y = self.ui.bt_top.text()
        w = self.ui.bt_width.text()
        h = self.ui.bt_height.text()
        num_ch = self.ui.cb_num_ch.currentText()
        cb_reverse_ch = self.ui.cb_reverse_ch.isChecked()
        if x != "" and y != "" and w != "" and h != "" and num_ch != "":
            if "ROI" not in self.ui.config:
                self.ui.config["ROI"] = {}
            self.ui.config["ROI"]["x"] = int(x)
            self.ui.config["ROI"]["y"] = int(y)
            self.ui.config["ROI"]["width"] = int(w)
            self.ui.config["ROI"]["height"] = int(h)
            self.ui.config["num_ch"] = int(num_ch)
            self.ui.config["cb_reverse_ch"] = cb_reverse_ch
            save_config(self.ui.config)
            if is_info:
                show_message("Thành công", "Lưu cấu hình thành công")
            self.ui.frame_main.show()
            return True
        else:
            show_message("Thất bại", "Vui lòng nhập đầy đủ thông tin")
            return False

    def finish_testing(self):
        if self.ui.is_admin:
            if self.save_config(is_info=False):
                show_message("Thành công", "Kết thúc cấu hình camera")
