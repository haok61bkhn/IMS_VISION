from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class InvertTool(PreprocessTool):
    name = "processor.Invert"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {}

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
            b, g, r = cv2.split(image)
            inversion_matrix = np.full_like(image, 255)
            b = cv2.subtract(inversion_matrix[:,:,0], b)
            g = cv2.subtract(inversion_matrix[:,:,1], g) 
            r = cv2.subtract(inversion_matrix[:,:,2], r)
            inverted = cv2.merge([b, g, r])
            default_result["image"] = inverted
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            print(e)
            return default_result, offsets, False, str(e)
