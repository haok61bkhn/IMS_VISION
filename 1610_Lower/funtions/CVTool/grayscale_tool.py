from .preprocess_tool import PreprocessTool
import cv2


class GrayScaleTool(PreprocessTool):
    name = "processor.Grayscale"
    color_space = "all"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {}

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            image = self.convert_color(image, self.color_space)
            default_result["image"] = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
