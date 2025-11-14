from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class ApplyMaskTool(PreprocessTool):
    name = "processor.ApplyMask"
    color_space = "bgr"
    input_settings = ["image", "mask"]
    output_settings = ["image"]
    properties = {}

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        mask = None
        default_result = {
            "image": None,
        }
        try:
            if "image" in params:
                image = params["image"]
            if "mask" in params:
                mask = params["mask"]
            if image is None:
                return default_result, offsets, False, "Image is None"
            image = self.convert_color(image, self.color_space)

            if mask is None:
                return default_result, offsets, False, "Mask is None"

            if len(mask.shape) == 3 and mask.shape[2] > 1:
                mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
            if mask.shape[:2] != image.shape[:2]:
                mask = cv2.resize(
                    mask, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_AREA
                )
            _, mask = cv2.threshold(mask, 30, 255, cv2.THRESH_BINARY_INV)
            result = cv2.bitwise_and(image, image, mask=mask)
            black_background = np.zeros_like(image)
            inv_mask = cv2.bitwise_not(mask)
            black_masked = cv2.bitwise_and(
                black_background, black_background, mask=inv_mask
            )
            final_result = cv2.add(result, black_masked)
            default_result["image"] = final_result
            return default_result, offsets, True, ""

        except Exception as e:
            print(e)
            return default_result, offsets, False, str(e)
