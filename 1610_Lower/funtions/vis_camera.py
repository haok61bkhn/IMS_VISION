import ctypes
import numpy as np
from VirtualFG import *
import time
import cv2

class VisCamera:
    def __init__(self, type="RGB", rotate=None):
        self.type = type
        self.cap = None
        self.rotate = rotate
        self.try_max = 3

    def get_camera_list(self):
        cameras = []
        VFG40.ST_InitSystem()
        VFG40.ST_UpdateDevice()
        camNum = ctypes.c_uint(0)
        VFG40.ST_GetAvailableCameraNum(ctypes.byref(camNum))
        
        for i in range(camNum.value):
            deviceID = ctypes.create_string_buffer(256)
            VFG40.ST_GetEnumDeviceID(i, deviceID, ctypes.byref(ctypes.c_uint32(256)))
            cameras.append(deviceID.value.decode())
        return cameras
    
    def connect(self):
        cameras = self.get_camera_list()
        if len(cameras) == 0:
            print("No cameras found.")
            return False
        self.hDevice = ctypes.c_int32(-1)
        status = VFG40.ST_OpenDevice(0, ctypes.byref(self.hDevice), 0)
        if status != MCAM_ERR_SUCCESS:
            print(f"Error: Failed to open device. Status: {status}")
            return False
        
        status = VFG40.ST_SetContinuousGrabbing(self.hDevice.value, MCAMU_CONTINUOUS_GRABBING_ENABLE)
        if status != MCAM_ERR_SUCCESS:
            print(f"Error: Failed to set continuous grabbing. Status: {status}")
            return False
        
        status = VFG40.ST_AcqStart(self.hDevice.value)
        if status != MCAM_ERR_SUCCESS:
            print(f"Error: Failed to start acquisition. Status: {status}")
            return False
        
        frame = self.read()
        if frame is None or frame.shape[0] == 0 or frame.shape[1] == 0:
            self.image_height = 0
            self.image_width = 0
            return False
        
        self.image_height, self.image_width = frame.shape[:2]
        return True

    def read(self):
        for _ in range(self.try_max):
            img_width, img_height = ctypes.c_int32(0), ctypes.c_int32(0)
            VFG40.ST_GetIntReg(self.hDevice.value, MCAM_WIDTH, ctypes.byref(img_width))
            VFG40.ST_GetIntReg(self.hDevice.value, MCAM_HEIGHT, ctypes.byref(img_height))
            
            buffer_size = img_width.value * img_height.value
            image_buffer = ctypes.create_string_buffer(buffer_size)
            
            status = VFG40.ST_GrabImage(self.hDevice.value, image_buffer, buffer_size)
            if status == MCAM_ERR_SUCCESS:
                return np.frombuffer(image_buffer, dtype=np.uint8).reshape((img_height.value, img_width.value))
            
            print(f"Error: GrabImage failed with status {status}. Attempting to reconnect...")
            if not self.reconnect():
                print("Reconnection failed. Retrying...")
            time.sleep(0.1)
        
        print("Failed to read image after multiple attempts.")
        return None

    def reconnect(self):
        VFG40.ST_AcqStop(self.hDevice.value)
        VFG40.ST_CloseDevice(self.hDevice.value)
        time.sleep(0.1)
        return self.connect()

if __name__ == "__main__":
    cameras = Camera()
    cameras.get_camera_list()
    status = cameras.connect()
    print(status)
    while True:
        frame = cameras.read()
        print(frame.shape)
        cv2.imshow('frame', frame)
        if cv2.waitKey(1) == ord('q'):
            break