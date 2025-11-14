import cv2
import numpy as np
import random


class Camera:
    def __init__(self, type="RGB", rotate=None):
        self.type = type
        self.rotate = rotate
        self.camera_width = 0
        self.camera_height = 0
        self.image_path = "images/test.jpg"
        self.check_connect()

    def reconnect(self, index):
        return True

    def check_connect(self):
        frame = cv2.imread(self.image_path)
        self.camera_width = frame.shape[1]
        self.camera_height = frame.shape[0]
        return True

    def read(self, index=0):
        frame = cv2.imread(self.image_path)
        if self.rotate is not None:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return frame

    def stop(self):
        pass
