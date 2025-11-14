from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class FilterSegTool(PreprocessTool):
    name = "processor.FilterSegTool"
    color_space = "bgr"
    input_settings = ["image", "segtooloutput", "segtoolid"]
    output_settings = ["image", "SegToolOutput", "Status", "ExportData"]
    properties = {
        "properties/segtoolid": {"segtoolid": str},
        "properties/classname": {"classname": str},
        "properties/min_area": {"min_area": float},
        "properties/num_objects": {"num_objects": int},
        "properties/object_index": {"object_index": int},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
            "SegToolOutput": None,
            "Status": False,
            "ExportData": True,
        }
        self.name = self.segtoolid + " Tool"
        try:
            if "image" in params:
                image = params["image"]

            if image is None:
                status = False
                message = "Image is None at {self.name}"
                return default_result, offsets, status, message

            image = self.convert_color(image, self.color_space)
            message = ""
            output_filter = []
            for det in params["segtooloutput"]:
                if det["class_name"] == self.classname and det["area"] >= self.min_area:
                    output_filter.append(det)

            if len(output_filter) == self.num_objects:
                object_index = self.object_index - 1
                if self.num_objects == 0:
                        default_result["image"] = image
                        default_result["Status"] = True
                        return (
                            default_result,
                            offsets,
                            default_result["Status"],
                            message,
                        )
                if object_index < 0 or object_index >= len(output_filter):
                    default_result["Status"] = False
                    message = f"{len(output_filter)} objects at {self.name}"
                else:
                   
                    output_filter = sorted(
                        output_filter, key=lambda x: (x["box"][1], x["box"][0])
                    )
                    result = output_filter[object_index]
                    points = np.array(result["polygon"], dtype=np.int32)
                    mask = np.zeros(image.shape[:2], dtype=np.uint8)
                    cv2.fillPoly(mask, [points], 255)
                    x, y, w, h = cv2.boundingRect(points)
                    cropped_img = image[y : y + h, x : x + w]
                    cropped_mask = mask[y : y + h, x : x + w]
                    cropped = cv2.bitwise_and(
                        cropped_img, cropped_img, mask=cropped_mask
                    )
                    default_result["RedToolOutput"] = result
                    default_result["image"] = cropped
                    default_result["Status"] = True
            else:
                default_result["Status"] = False
                message = f"{len(output_filter)} objects at {self.name}"
            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            return default_result, offsets, False, str(e) + f" at {self.name}"
