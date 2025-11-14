from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class FindContourTool(PreprocessTool):
    name = "processor.FindContourTool"
    color_space = "gray"
    mode_maps = {
        "RETR_EXTERNAL": cv2.RETR_EXTERNAL,
        "RETR_LIST": cv2.RETR_LIST,
        "RETR_CCOMP": cv2.RETR_CCOMP,
        "RETR_TREE": cv2.RETR_TREE,
    }
    method_maps = {
        "CHAIN_APPROX_NONE": cv2.CHAIN_APPROX_NONE,
        "CHAIN_APPROX_SIMPLE": cv2.CHAIN_APPROX_SIMPLE,
        "CHAIN_APPROX_TC89_L1": cv2.CHAIN_APPROX_TC89_L1,
        "CHAIN_APPROX_TC89_KCOS": cv2.CHAIN_APPROX_TC89_KCOS,
    }

    input_settings = ["image"]
    output_settings = ["contour_output"]
    properties = {
        "properties/load_mode": {"mode": str},
        "properties/load_method": {"method": str},
        "properties/load_topk": {"topk": int},
        "properties/load_min_area": {"min_area": int},
    }

    def __init__(self):
        pass

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "contour_output": [],
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            image = self.convert_color(image, self.color_space)
            contours, _ = cv2.findContours(
                image,
                FindContourTool.mode_maps[self.mode],
                FindContourTool.method_maps[self.method],
            )
            contours = sorted(contours, key=cv2.contourArea, reverse=True)
            polygons = []
            for contour in contours[: self.topk]:
                polygon = contour.reshape(-1, 2).tolist()
                temp_mask = np.zeros_like(image)
                cv2.fillPoly(temp_mask, [contour], 1)
                area = cv2.countNonZero(cv2.bitwise_and(temp_mask, image))
                area_contour = cv2.contourArea(contour)
                x_min = int(np.min(contour[:, :, 0]))
                y_min = int(np.min(contour[:, :, 1]))
                x_max = int(np.max(contour[:, :, 0]))
                y_max = int(np.max(contour[:, :, 1]))
                if (
                    area > self.min_area
                    and area / area_contour >= 0.8
                    and len(polygon) >= 3
                ):
                    polygons.append(
                        {
                            "class_name": "contour",
                            "polygon": polygon,
                            "area": area,
                            "box": [x_min, y_min, x_max, y_max],
                        }
                    )
            default_result["contour_output"] = polygons
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, "Error: " + str(e)

    @staticmethod
    def predict_image(image, mode, method, topk=1, min_area=100):
        if image.shape[2] == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        contours, _ = cv2.findContours(
            image, FindContourTool.mode_maps[mode], FindContourTool.method_maps[method]
        )
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        polygons = []
        for contour in contours[:topk]:
            polygon = contour.reshape(-1, 2).tolist()
            temp_mask = np.zeros_like(image)
            cv2.fillPoly(temp_mask, [contour], 1)
            area_contour = cv2.contourArea(contour)
            x_min = int(np.min(contour[:, :, 0]))
            y_min = int(np.min(contour[:, :, 1]))
            x_max = int(np.max(contour[:, :, 0]))
            y_max = int(np.max(contour[:, :, 1]))
            if area_contour > min_area and len(polygon) >= 3:
                polygons.append(
                    {
                        "class_name": "contour",
                        "polygon": polygon,
                        "area": area_contour,
                        "box": [int(x_min), int(y_min), int(x_max), int(y_max)],
                    }
                )
        output = {"contour_output": polygons}
        return str(output)
