from .preprocess_tool import PreprocessTool
import cv2


class ColorMaskerTool(PreprocessTool):
    name = "processor.ColorMasker"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["mask"]
    properties = {
        "properties/load_lowerH": {"lower_h": int},
        "properties/load_lowerS": {"lower_s": int},
        "properties/load_lowerV": {"lower_v": int},
        "properties/load_upperH": {"upper_h": int},
        "properties/load_upperS": {"upper_s": int},
        "properties/load_upperV": {"upper_v": int},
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
                return default_result, offsets, False, "Image is None"
            image = self.convert_color(image, self.color_space)
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            lower_bound = (self.lower_h, self.lower_s, self.lower_v)
            upper_bound = (self.upper_h, self.upper_s, self.upper_v)
            mask = cv2.inRange(hsv, lower_bound, upper_bound)
            mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            default_result["mask"] = mask_bgr
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
