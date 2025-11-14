from PyQt5 import QtWidgets
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from .tools import save_config, check_connect_plc, get_available_com_ports
from .camera import Camera
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QListView
from .ui_tools import show_message, open_zip_file
import os
import shutil
import zipfile

class DeviceUI(QtWidgets.QTabWidget):
    def __init__(self, parent, ui):
        super().__init__(parent)
        self.ui = ui
        self.hide()
        self.camera_status = False
        self.plc_status = False
        self.init_event()
        self.init_list_plc_port()
        self.init_list_ip_camera()

    def init_event(self):
        self.ui.bn_cam_connect.clicked.connect(self.connect_camera)
        self.ui.bn_plc_connect.clicked.connect(self.connect_plc)
        self.ui.lv_comport.setSelectionMode(QListView.SingleSelection)
        self.ui.lv_comport.setViewMode(QListView.IconMode)

    def init(self):
        self.ui.lv_comport.setEnabled(True)
        self.ui.bt_baudrate.setEnabled(True)
        self.ui.bt_timeout.setEnabled(True)
        self.ui.bn_plc_connect.setEnabled(True)
        self.ui.bn_cam_connect.setEnabled(True)
        if not self.ui.is_admin:
            self.connect_camera()
            self.connect_plc()
            self.ui.show_main()
            self.ui.frame_camera_setting.hide()
            self.ui.frame_device.hide()
            self.ui.frame_main.show()

    def init_list_plc_port(self):
        self.coms = get_available_com_ports()
        self.port_model = QStandardItemModel()
        self.ui.lv_comport.setModel(self.port_model)
        for x in self.coms.keys():
            item = QStandardItem(x)
            self.port_model.appendRow(item) 

    def init_list_ip_camera(self):
        try:
            self.ip_cameras = []
            self.ui.list_ip_cam.clear()
            self.ui.list_ip_cam.addItem("TestImage")
            cam = Camera()
            self.ip_cameras = cam.get_device_info()
            if self.ip_cameras and len(self.ip_cameras) > 0:
                for per in self.ip_cameras:
                    serial_number = per.get("serial_number", "Unknown Serial Number")
                    model = per.get("model_name", "Unknown Model")                        
                    self.ui.list_ip_cam.addItem(serial_number + " - " + model)
        except Exception as e:
            print("Lỗi khi khởi tạo danh sách camera:", e)
            self.ui.list_ip_cam.clear()
            self.ui.list_ip_cam.addItem("Lỗi khi lấy danh sách camera")
            self.ui.list_ip_cam.setCurrentIndex(0)

    def set_index_port(self, com_port):
        column_index = 0
        if com_port not in self.coms.keys():
            com_port = "None"
        keys_list = list(self.coms.keys())
        index = self.port_model.index(keys_list.index(com_port), column_index)
        self.ui.lv_comport.setCurrentIndex(index)

    def set_index_camera(self, index):
        column_index = 0
        index = self.camera_color_model.index(index, column_index)
        self.ui.list_camera_color.setCurrentIndex(index)

    def setup_plc_config(self, config, is_admin):
        if "PORT" in config:
            self.set_index_port(config["PORT"])
        else:
            self.set_index_port("None")
        if "BAUDRATE" in config:
            self.ui.bt_baudrate.setText(str(config["BAUDRATE"]))
        if "TIMEOUT" in config:
            self.ui.bt_timeout.setText(str(config["TIMEOUT"]))

        if not is_admin:
            self.ui.lv_comport.setEnabled(False)
            self.ui.bt_baudrate.setEnabled(False)
            self.ui.bt_timeout.setEnabled(False)

    def setup_camera_config(self, config, is_admin):
        try:
            if "SERIAL_NUMBER" in config:
                for i, per in enumerate(self.ip_cameras):
                    if per.get("serial_number", "Unknown Serial Number") == config["SERIAL_NUMBER"]:
                        self.set_index_ip_camera(i+1)
                        return
                if len(self.ip_cameras) >0:
                    self.set_index_ip_camera(1)
            
            else:
                self.set_index_ip_camera(0)
        except Exception as e:
            print("Lỗi khi setup camera config:", e)
            self.set_index_ip_camera(0)
            
    def set_index_ip_camera(self, index):
        self.ui.list_ip_cam.setCurrentIndex(index)
        
    def clear_infor_form(self):
        self.ui.device_id.setText("")
        self.ui.password.setText("")
        self.ui.device_ip.setText("")

    def check_camera_connect(self, camera_type,ip):
        try:
            self.ui.camera = Camera(camera_type,device_index=ip)
            return self.ui.camera.connect()
        except Exception as e:
            print(e)
            return False

    def connect_camera(self):
        index_ip_camera = self.ui.list_ip_cam.currentIndex()
        if index_ip_camera == 0:
            from .camera_test import Camera
            self.ui.camera = Camera()
            is_success = True
        else:
            is_success = self.check_camera_connect(0,index_ip_camera-1)
           
        if is_success:
            if self.ui.is_admin:
                self.save_config()
                show_message("Thành công", "Kết nối camera thành công")
            self.ui.bn_cam_connect.setEnabled(False)
            self.camera_status = True
        else:
            show_message("Thất bại", "Kết nối camera thất bại")
            return
        if self.camera_status and self.plc_status:
            self.ui.frame_camera_setting.show()
            
    def connect_plc(self):
        current_index = self.ui.lv_comport.selectedIndexes()[0]
        port = self.port_model.data(current_index, Qt.DisplayRole)
        baudrate = self.ui.bt_baudrate.text()
        timeout = self.ui.bt_timeout.text()
        if baudrate == "":
            show_message(False, "Vui lòng nhập BAUDRATE")
            return
        if timeout == "":
            show_message(False, "Vui lòng nhập TIMEOUT")
            return
        if port != "None":
            plc = check_connect_plc(self.coms[port], baudrate, timeout)
            if plc is None:
                is_success = False
            else:
                is_success = True
                self.ui.plc = plc
        else:
            is_success = True
            self.ui.plc = None
        if is_success:
            self.plc_status = True
            self.ui.bn_plc_connect.setEnabled(False)
            self.ui.lv_comport.setEnabled(False)
            self.ui.bt_baudrate.setEnabled(False)
            self.ui.bt_timeout.setEnabled(False)
            self.save_config()
            if self.ui.is_admin:
                show_message("Thành công", "Kết nối PLC thành công")
        else:
            show_message("Thất bại", "Kết nối PLC thất bại")
            return
        if self.camera_status and self.plc_status:
            self.ui.frame_camera_setting.show()


    def save_config(self):
        if self.ui.lv_comport.selectedIndexes():
            current_index = self.ui.lv_comport.selectedIndexes()[0]
            port = self.port_model.data(current_index, Qt.DisplayRole)
        else:
            port = "None"
        baudrate = self.ui.bt_baudrate.text()
        timeout = self.ui.bt_timeout.text()
        if self.ui.list_ip_cam.currentIndex() != 0:
            camera = self.ui.list_ip_cam.currentText()
            camera = camera.split(" - ")[0]
        else:
            camera = "TestImage"
       
        if "PLC" not in self.ui.config:
            self.ui.config["PLC"] = {}
        if port != "None":
            self.ui.config["PLC"]["PORT"] = port
        else:
            if "PORT" in self.ui.config["PLC"]:
                del self.ui.config["PLC"]["PORT"]
        if baudrate != "":
            self.ui.config["PLC"]["BAUDRATE"] = str(baudrate)
        else:
            if "BAUDRATE" in self.ui.config["PLC"]:
                del self.ui.config["PLC"]["BAUDRATE"]
        if timeout != "":
            self.ui.config["PLC"]["TIMEOUT"] = str(timeout)
        else:
            if "TIMEOUT" in self.ui.config["PLC"]:
                del self.ui.config["PLC"]["TIMEOUT"]
                
        self.ui.config["CAMERA"]["SERIAL_NUMBER"] = camera
        save_config(self.ui.config)
