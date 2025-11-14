from pyflycap2.interface import CameraContext
from pyflycap2.interface import Camera as Cam
import cv2
import numpy as np
from custom_logger import logger


class Camera:
    def __init__(self, type="YUV_442"):
        self.type = type
        self.cap = None
        self.try_cout = 0
        self.try_max = 3
    

    def check_connect(
        self,
    ):
        cc = CameraContext()
        cc.rescan_bus()
        self.cam_serials = cc.get_gige_cams()
        if len(self.cam_serials) == 0:
            return False
        return self.connect_camera()

    def connect_camera(self):
        self.cap = Cam(serial=self.cam_serials[0])
        self.cap.connect()
        self.cap.start_capture()
        frame = self.read()
        if frame is None:
            return False
        self.camera_width = frame.shape[1]
        self.camera_height = frame.shape[0]
        return True

    def yuv422_to_bgr(self,image_data, rows, cols, format="UYVY"):
        try:
            image = image_data.reshape((rows, cols, 2))
            
            if format == "YUYV":
                image_bgr = cv2.cvtColor(image, cv2.COLOR_YUV2BGR_YUYV)
            elif format == "UYVY":
                image_bgr = cv2.cvtColor(image, cv2.COLOR_YUV2BGR_UYVY)
            else:
                raise ValueError("Unsupported format")

            return image_bgr
        except Exception as e:
            print(f"Conversion Error: {e}")
            return None

    def read(self,index=0):
        try:
            if self.try_cout >= self.try_max:
                # self.ui.message("Thất bại", "Kết nối camera thất bại")
                logger.error("Kết nối camera thất bại")
                print("Kết nối camera thất bại")
                return None
            self.cap.read_next_image()
            image = self.cap.get_current_image()
            rows = image["rows"]
            cols = image["cols"]
            stride = image["stride"]
            data_size = image["data_size"]
            pix_fmt = image["pix_fmt"]
            buffer = image["buffer"]
            image_data = np.frombuffer(buffer, dtype=np.uint8, count=data_size)
            if self.type == "RGB":
                image = image_data.reshape(rows, cols, 3)
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            elif self.type == "YUV_442":
                image =  self.yuv422_to_bgr(image_data,rows,cols)
            self.try_cout = 0
            return image
        except:
            self.try_cout += 1
            return self.read()

    def stop(self):
        if self.cap is not None:
            self.cap.disconnect()

if __name__=="__main__":
    camera= Camera()
    camera.check_connect()
    camera.connect_camera()
    frame = camera.read()
    cv2.write("a.jpg",frame)