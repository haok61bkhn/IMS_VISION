import cv2
import sys
import copy
import numpy as np
from ctypes import *

sys.path.append("./MvImportOrangepi")
from .MvImportOrangepi.MvCameraControl_class import *


class Camera:
    def __init__(self, rotate=None, device_index=None):
        self.cam = None
        self.deviceList = None
        self.data_buf = None
        self.nPayloadSize = 0
        self.is_connected = False
        self.device_index_connect = device_index
        self.camera_width = 0
        self.camera_height = 0

    def enum_devices(self):
        self.deviceList = MV_CC_DEVICE_INFO_LIST()
        tlayerType = MV_GIGE_DEVICE | MV_USB_DEVICE

        ret = MvCamera.MV_CC_EnumDevices(tlayerType, self.deviceList)
        if ret != 0:
            print("enum devices fail! ret[0x%x]" % ret)
            return False

        if self.deviceList.nDeviceNum == 0:
            print("find no device!")
            return False

        return True

    def get_device_info(self):
        device_info = []
        self.deviceList = MV_CC_DEVICE_INFO_LIST()
        tlayerType = MV_GIGE_DEVICE | MV_USB_DEVICE

        ret = MvCamera.MV_CC_EnumDevices(tlayerType, self.deviceList)
        if ret != 0:
            print("enum devices fail! ret[0x%x]" % ret)
            return False

        if self.deviceList.nDeviceNum == 0:
            print("find no device!")
            return False
        for i in range(0, self.deviceList.nDeviceNum):
            dist_camera = {}
            mvcc_dev_info = cast(
                self.deviceList.pDeviceInfo[i], POINTER(MV_CC_DEVICE_INFO)
            ).contents
            serial_bytes = bytearray(
                mvcc_dev_info.SpecialInfo.stGigEInfo.chSerialNumber
            )
            serial_str = serial_bytes.decode("utf-8").rstrip("\x00")
            dist_camera["serial_number"] = serial_str
            if mvcc_dev_info.nTLayerType == MV_GIGE_DEVICE:
                strModeName = ""
                for per in mvcc_dev_info.SpecialInfo.stGigEInfo.chModelName:
                    strModeName = strModeName + chr(per)
                split_model_name = strModeName.split("\x00")
                dist_camera["model_name"] = split_model_name[0]
                nip1 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0xFF000000
                ) >> 24
                nip2 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x00FF0000
                ) >> 16
                nip3 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x0000FF00
                ) >> 8
                nip4 = mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x000000FF
                dist_camera["ip"] = "%d.%d.%d.%d" % (nip1, nip2, nip3, nip4)
            elif mvcc_dev_info.nTLayerType == MV_USB_DEVICE:
                strDeviceName = "\nu3v device: [%d]" % i
                print(strDeviceName)
                dist_camera["device_name"] = strDeviceName
                strModeName = ""
                for per in mvcc_dev_info.SpecialInfo.stUsb3VInfo.chModelName:
                    if per == 0:
                        break
                    strModeName = strModeName + chr(per)
                dist_camera["model_name"] = strModeName
            device_info.append(dist_camera)
        return device_info

    def _print_device_info(self):
        """Print information about found devices"""
        for i in range(0, self.deviceList.nDeviceNum):
            mvcc_dev_info = cast(
                self.deviceList.pDeviceInfo[i], POINTER(MV_CC_DEVICE_INFO)
            ).contents
            if mvcc_dev_info.nTLayerType == MV_GIGE_DEVICE:
                print("\ngige device: [%d]" % i)
                strModeName = ""
                for per in mvcc_dev_info.SpecialInfo.stGigEInfo.chModelName:
                    strModeName = strModeName + chr(per)
                print("device model name: %s" % strModeName)

                nip1 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0xFF000000
                ) >> 24
                nip2 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x00FF0000
                ) >> 16
                nip3 = (
                    mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x0000FF00
                ) >> 8
                nip4 = mvcc_dev_info.SpecialInfo.stGigEInfo.nCurrentIp & 0x000000FF
                print("current ip: %d.%d.%d.%d\n" % (nip1, nip2, nip3, nip4))
            elif mvcc_dev_info.nTLayerType == MV_USB_DEVICE:
                print("\nu3v device: [%d]" % i)
                strModeName = ""
                for per in mvcc_dev_info.SpecialInfo.stUsb3VInfo.chModelName:
                    if per == 0:
                        break
                    strModeName = strModeName + chr(per)
                print("device model name: %s" % strModeName)

    def is_connecteds(self):
        try:
            if hasattr(self, "cam") and hasattr(self.cam, "MV_CC_IsDeviceConnected"):
                ret = self.cam.MV_CC_IsDeviceConnected()
                return ret == 1  # 1 means connected, 0 means not connected
            return getattr(self, "is_connected", False)
        except Exception as e:
            print(f"Error checking connection: {e}")
            return False

    def connect(self):
        try:
            if not self.enum_devices():
                return False
                """Connect to camera with specified device index"""
            if (
                not self.deviceList
                or self.device_index_connect >= self.deviceList.nDeviceNum
            ):
                print("Invalid device index!")
                return False

            # Create camera instance
            self.cam = MvCamera()
            stDeviceList = cast(
                self.deviceList.pDeviceInfo[self.device_index_connect],
                POINTER(MV_CC_DEVICE_INFO),
            ).contents

            # Create handle
            ret = self.cam.MV_CC_CreateHandle(stDeviceList)
            if ret != 0:
                print("create handle fail! ret[0x%x]" % ret)
                return False

            # Open device
            ret = self.cam.MV_CC_OpenDevice(MV_ACCESS_Exclusive, 0)
            if ret != 0:
                print("open device fail! ret[0x%x]" % ret)
                return False

            # Set optimal packet size for GigE camera
            if stDeviceList.nTLayerType == MV_GIGE_DEVICE:
                nPacketSize = self.cam.MV_CC_GetOptimalPacketSize()
                if int(nPacketSize) > 0:
                    ret = self.cam.MV_CC_SetIntValue("GevSCPSPacketSize", nPacketSize)
                    if ret != 0:
                        print("Warning: Set Packet Size fail! ret[0x%x]" % ret)

            # Set trigger mode off
            ret = self.cam.MV_CC_SetEnumValue("TriggerMode", MV_TRIGGER_MODE_OFF)
            if ret != 0:
                print("set trigger mode fail! ret[0x%x]" % ret)
                return False

            # Get payload size
            stParam = MVCC_INTVALUE()
            memset(byref(stParam), 0, sizeof(MVCC_INTVALUE))
            ret = self.cam.MV_CC_GetIntValue("PayloadSize", stParam)
            if ret != 0:
                print("get payload size fail! ret[0x%x]" % ret)
                return False

            self.nPayloadSize = stParam.nCurValue
            self.data_buf = (c_ubyte * self.nPayloadSize)()
            self.is_connected = True
            if not self.start_grabbing():
                self.disconnect()
                return False
            frame = self.read()
            self.camera_width = frame.shape[1]
            self.camera_height = frame.shape[0]
            return True
        except Exception as e:
            print(f"Error connecting to camera: {e}")
            return False

    def start_grabbing(self):
        """Start grabbing frames"""
        if not self.is_connected:
            print("Camera not connected!")
            return False

        ret = self.cam.MV_CC_StartGrabbing()
        if ret != 0:
            print("start grabbing fail! ret[0x%x]" % ret)
            return False
        return True

    def read(self, camera_index=0):
        # return cv2.imread("chay.jpg")
        if not self.is_connected:
            return None
        stDeviceList = MV_FRAME_OUT_INFO_EX()
        memset(byref(stDeviceList), 0, sizeof(stDeviceList))
        ret = self.cam.MV_CC_GetOneFrameTimeout(
            byref(self.data_buf), self.nPayloadSize, stDeviceList, 1000
        )
        if ret == 0:
            data = np.frombuffer(self.data_buf, dtype=np.uint8)
            pixel_type = stDeviceList.enPixelType
            if pixel_type == 0x01080001:
                expected_size = stDeviceList.nHeight * stDeviceList.nWidth
                frame = data[:expected_size].reshape(
                    (stDeviceList.nHeight, stDeviceList.nWidth)
                )
                frame = cv2.cvtColor(frame, cv2.COLOR_BAYER_GR2RGB)
            elif pixel_type == 0x01080008:
                expected_size = stDeviceList.nHeight * stDeviceList.nWidth
                frame = data[:expected_size].reshape(
                    (stDeviceList.nHeight, stDeviceList.nWidth)
                )
                frame = cv2.cvtColor(frame, cv2.COLOR_BAYER_GR2RGB)

            elif pixel_type == 0x02180014:
                expected_size = stDeviceList.nHeight * stDeviceList.nWidth * 3
                frame = data[:expected_size].reshape(
                    (stDeviceList.nHeight, stDeviceList.nWidth, 3)
                )

            elif pixel_type == 0x01080009:
                expected_size = stDeviceList.nHeight * stDeviceList.nWidth
                frame = data[:expected_size].reshape(
                    (stDeviceList.nHeight, stDeviceList.nWidth)
                )
                frame = cv2.cvtColor(frame, cv2.COLOR_BAYER_RG2RGB)

            elif pixel_type == 0x0210001F:
                expected_size = (
                    stDeviceList.nHeight * stDeviceList.nWidth * 2
                )  # 2 bytes per pixel
                frame = data[:expected_size].reshape(
                    (stDeviceList.nHeight, stDeviceList.nWidth, 2)
                )
                frame = cv2.cvtColor(frame, cv2.COLOR_YUV2BGR_UYVY)
            else:
                print(f"Unknown pixel format: {hex(pixel_type)}")
                return None

        return frame

    def stop_grabbing(self):
        """Stop grabbing frames"""
        if not self.is_connected:
            return

        ret = self.cam.MV_CC_StopGrabbing()
        if ret != 0:
            print("stop grabbing fail! ret[0x%x]" % ret)

    def start(self):
        print("start")
        self.start_grabbing()

    def disconnect(self):
        print("stop")
        """Disconnect from camera"""
        if not self.is_connected:
            return

        self.stop_grabbing()

        # Close device
        ret = self.cam.MV_CC_CloseDevice()
        if ret != 0:
            print("close device fail! ret[0x%x]" % ret)

        # Destroy handle
        ret = self.cam.MV_CC_DestroyHandle()
        if ret != 0:
            print("destroy handle fail! ret[0x%x]" % ret)

        self.is_connected = False
        del self.data_buf
        self.data_buf = None

    def reconnect(self):
        """Reconnect to camera"""
        self.disconnect()
        return self.connect()


def main():
    # Create camera controller instance
    camera = Camera()
    if not camera.connect(0):
        return
    try:
        while True:
            frame, _ = camera.read()
            if frame is not None:
                cv2.imshow("Camera Feed", frame)

                # Break the loop if 'q' is pressed
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        camera.disconnect()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
