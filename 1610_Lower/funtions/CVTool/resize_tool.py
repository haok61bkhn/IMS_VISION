from .preprocess_tool import PreprocessTool
import cv2


class ResizeTool(PreprocessTool):
    name = "processor.Resize"
    color_space = "all"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {
        "properties/load_width": {"width": int},
        "properties/load_height": {"height": int},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        image = None
        default_result = {
            "image": None,
        }
        offsets = None
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            image = self.convert_color(image, self.color_space)
            default_result["image"] = cv2.resize(
                image.copy(), (self.width, self.height)
            )
            offsets = {
                "ratio_width": self.width / image.shape[1],
                "ratio_height": self.height / image.shape[0],
            }
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
