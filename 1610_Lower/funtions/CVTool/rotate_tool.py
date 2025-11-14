from .preprocess_tool import PreprocessTool
import cv2


class RotateTool(PreprocessTool):
    name = "processor.Rotate"
    color_space = "all"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {
        "properties/load_angle": {"angle": int},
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
            center = (image.shape[1] // 2, image.shape[0] // 2)
            rot_matrix = cv2.getRotationMatrix2D(center, self.angle, 1.0)
            offsets = {
                "rotation": self.angle,
            }
            default_result["image"] = cv2.warpAffine(
                image.copy(), rot_matrix, (image.shape[1], image.shape[0])
            )
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
