import cv2
import numpy as np
from .preprocess_tool import PreprocessTool
# from pyzbar.pyzbar import decode as qr_decode


class QRTool(PreprocessTool):

    name = "processor.QRTool"
    color_space = "gray"
    input_settings = ["image"]
    output_settings = ["Image", "QRToolOutput", "Text", "Status"]
    properties = {}

    def __init__(self):
        super().__init__()
        self.qr_detector = cv2.QRCodeDetector()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "QRToolOutput": None,
            "Text": "",
            "Status": False,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            default_result["Image"] = image.copy()
            image = self.convert_color(image, self.color_space)
            blurred_image = cv2.GaussianBlur(image.copy(), (1, 1), 0)
            qr = qr_decode(blurred_image)
            qrCodeData = ""
            box = []
            if len(qr) > 0:
                qr_result = {}
                qrCodeData = qr[0].data.decode("utf-8")
                box = [
                    qr[0].rect.left,
                    qr[0].rect.top,
                    qr[0].rect.width + qr[0].rect.left,
                    qr[0].rect.height + qr[0].rect.top,
                ]
                qr_result["text"] = qrCodeData
                qr_result["bbox"] = box
                default_result["QRToolOutput"] = qr_result
                default_result["Text"] = qrCodeData
                default_result["Status"] = True
            message = ""
            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
