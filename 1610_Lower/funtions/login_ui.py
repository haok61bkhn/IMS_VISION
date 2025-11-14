from PyQt5 import QtWidgets
from .ui_tools import show_message

class LoginUI(QtWidgets.QTabWidget):
    def __init__(self, parent, ui):
        super().__init__(parent)
        self.is_login = False
        self.parent = parent
        self.ui = ui
        self.hide()
        self.ui.bt_direct_login.clicked.connect(self.direct_login)
        self.ui.bt_edit_login.clicked.connect(self.edit_login)

    def clear(self):
        if self.is_login:
            self.ui.bt_username.setText("")
            self.ui.bt_password.setText("")

    def login_success(self):
        self.ui.frame_device.show()
        self.ui.show_device_manager()
        self.ui.device_manager.init()

    def direct_login(self):
        self.ui.lab_user.setText("User")
        self.ui.is_admin = False
        self.login_success()

    def edit_login(self):
        if not self.ui.lock:
            self.ui.lab_user.setText("Admin")
            self.ui.is_admin = True
            self.ui.show_device_manager()
            self.login_success()
        else:
            show_message("Thất bại", "Vui lòng đăng nhập")