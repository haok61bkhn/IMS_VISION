from .preprocess_tool import PreprocessTool
import cv2


class BlurTool(PreprocessTool):
    name = "processor.Blur"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["image"]
    properties = {
        "properties/load_kernel_size": {"kernel_size": int},
        "properties/load_blur_type": {"blur_type": str},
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
            if self.kernel_size % 2 == 0:
                self.kernel_size += 1
            kernel = (self.kernel_size, self.kernel_size)
            if self.blur_type == "Blur":
                result = cv2.blur(image, kernel)
            elif self.blur_type == "GaussianBlur":
                result = cv2.GaussianBlur(image, kernel, 0)
            elif self.blur_type == "MedianBlur":
                result = cv2.medianBlur(image, self.kernel_size)
            else:
                result = cv2.blur(image, kernel)
            default_result["image"] = result
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
