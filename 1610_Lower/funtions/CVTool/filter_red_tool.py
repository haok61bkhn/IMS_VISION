from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class FilterRedTool(PreprocessTool):
    name = "processor.FilterRedTool"
    color_space = "bgr"
    input_settings = ["image", "redtooloutput", "redtoolid"]
    output_settings = ["image", "RedToolOutput", "Status", "ExportData"]
    properties = {
        # "properties/redtooloutput": {"redtooloutput": str},
        "properties/redtoolid": {"redtoolid": str},
        "properties/threshold": {"threshold": int},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
            "RedToolOutput": None,
            "Status": False,
            "ExportData": True,
        }
        self.name = self.redtoolid + " Tool"
        try:
            if "image" in params:
                image = params["image"]

            if image is None:
                status = False
                message = "Image is None at {self.name}"
                return default_result, offsets, status, message

            image = self.convert_color(image, self.color_space)
            message = ""
            class_name = params["redtooloutput"]["class_name"]
            score = params["redtooloutput"]["score"]

            if score >= self.threshold and class_name == "OK":
                default_result["image"] = image
                default_result["Status"] = True
                result = {
                    "class_name": class_name,
                    "score": score,
                }
                default_result["RedToolOutput"] = result
                default_result["ExportData"] = False
                return (
                    default_result,
                    offsets,
                    default_result["Status"],
                    message,
                )
            else:
                default_result["Status"] = False
                message = f"Predict {score} at Class {class_name} at {self.name}"
            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            return default_result, offsets, False, str(e) + f" at {self.name}"
