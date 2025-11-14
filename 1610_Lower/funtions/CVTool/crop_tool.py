from .preprocess_tool import PreprocessTool
import cv2


class CropTool(PreprocessTool):
    name = "processor.Crop"
    color_space = "all"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {
        "properties/load_x": {"x": int},
        "properties/load_y": {"y": int},
        "properties/load_width": {"width": int},
        "properties/load_height": {"height": int},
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
                return default_result, offsets, False, "Image is None"
            image = self.convert_color(image, self.color_space)
            y1 = max(0, self.y)
            y2 = min(image.shape[0] - 1, self.y + self.height)
            x1 = max(0, self.x)
            x2 = min(image.shape[1] - 1, self.x + self.width)

            if y1 >= y2 or x1 >= x2:
                return default_result, offsets, False, "Invalid crop area"

            crop_image = image[y1:y2, x1:x2].copy()
            default_result["image"] = crop_image
            message = ""
            offsets = {
                "x": x1,
                "y": y1,
                "width": x2 - x1,
                "height": y2 - y1,
            }
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
