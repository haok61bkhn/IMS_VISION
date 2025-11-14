from .preprocess_tool import PreprocessTool
import cv2


class FlipTool(PreprocessTool):
    name = "processor.Flip"
    color_space = "all"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {
        "properties/load_direction": {"direction": str},
    }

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
            if self.direction == "horizontal":
                result = cv2.flip(image.copy(), 1)
            elif self.direction == "vertical":
                result = cv2.flip(image.copy(), 0)
            elif self.direction == "both":
                result = cv2.flip(image.copy(), -1)
            offsets = {
                "flip": self.direction,
            }
            default_result["image"] = result
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
