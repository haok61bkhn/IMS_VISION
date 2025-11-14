from .preprocess_tool import PreprocessTool
import cv2


class ThresholdTool(PreprocessTool):
    name = "processor.Threshold"
    color_space = "gray"
    input_settings = ["image"]
    output_settings = ["mask"]
    properties = {
        "properties/load_thresh_value": {"thresh_value": int},
        "properties/load_max_value": {"max_value": int},
        "properties/load_thresh_type": {"thresh_type": str},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "mask": None,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            gray = self.convert_color(image, self.color_space)
            thresh_type = self.thresh_type
            if thresh_type == "THRESH_BINARY":
                thresh_type = cv2.THRESH_BINARY
            elif thresh_type == "THRESH_BINARY_INV":
                thresh_type = cv2.THRESH_BINARY_INV
            elif thresh_type == "THRESH_TRUNC":
                thresh_type = cv2.THRESH_TRUNC
            elif thresh_type == "THRESH_TOZERO":
                thresh_type = cv2.THRESH_TOZERO
            elif thresh_type == "THRESH_TOZERO_INV":
                thresh_type = cv2.THRESH_TOZERO_INV
            _, result = cv2.threshold(
                gray, self.thresh_value, self.max_value, thresh_type
            )
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
            default_result["mask"] = result
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
