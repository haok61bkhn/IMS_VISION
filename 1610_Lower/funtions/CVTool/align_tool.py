from .preprocess_tool import PreprocessTool
import cv2
import numpy as np
from typing import Tuple, Optional
import ast


class AlignTool(PreprocessTool):
    name = "processor.AlignTool"
    color_space = "bgr"
    input_settings = ["image", "output_tool"]
    output_settings = ["image"]
    properties = {}

    def __init__(self):
        super().__init__()

    @staticmethod
    def order_points(pts: np.ndarray) -> np.ndarray:
        """Order points in clockwise order starting from top-left"""
        rect = np.zeros((4, 2), dtype=np.float32)

        # Top-left will have smallest sum
        # Bottom-right will have largest sum
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]

        # Top-right will have smallest difference
        # Bottom-left will have largest difference
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]

        return rect

    @staticmethod
    def four_point_transform(
        image: np.ndarray, pts: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Apply perspective transform using 4 points"""
        # Get ordered rectangle points
        rect = AlignTool.order_points(pts)
        (tl, tr, br, bl) = rect

        # Compute width of new image
        widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        maxWidth = max(int(widthA), int(widthB))

        # Compute height of new image
        heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        maxHeight = max(int(heightA), int(heightB))

        # Construct destination points
        dst = np.array(
            [
                [0, 0],
                [maxWidth - 1, 0],
                [maxWidth - 1, maxHeight - 1],
                [0, maxHeight - 1],
            ],
            dtype=np.float32,
        )

        # Calculate perspective transform matrix and apply it
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))

        return warped, M

    @staticmethod
    def align_image(
        image: np.ndarray, points: np.ndarray
    ) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """Align image using 4 points"""
        if points.shape != (4, 2):
            return None, None

        try:
            warped, matrix = AlignTool.four_point_transform(
                image, points.astype(np.float32)
            )
            return warped, matrix
        except:
            return None, None

    @staticmethod
    def predict_image(image, output_tool):
        output_tool = ast.literal_eval(output_tool)
        output_tool_name = list(output_tool.keys())[0]
        output_tool = output_tool[output_tool_name]
        if len(output_tool) != 4:
            return None, None
        points = []
        for output in output_tool:
            box = output["box"]
            points.append([int((box[0] + box[2]) / 2), int((box[1] + box[3]) / 2)])
        points = np.array(points, dtype=np.float32)
        image, matrix = AlignTool.align_image(image, points)
        return image, matrix

    def process_image(self, params):
        image = None
        offsets = None
        output_tool = None
        default_result = {
            "image": None,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                return default_result, offsets, False, "Image is None"
            image = self.convert_color(image, self.color_space)
            output_tool = params["output_tool"]
            if len(output_tool) != 4:
                return (
                    default_result,
                    offsets,
                    False,
                    f"Output tool is {len(output_tool)} points not 4 points",
                )
            points = []
            for output in output_tool:
                box = output["box"]
                points.append([int((box[0] + box[2]) / 2), int((box[1] + box[3]) / 2)])
            points = np.array(points, dtype=np.float32)
            image, matrix = AlignTool.align_image(image, points)
            default_result["image"] = image
            return default_result, offsets, True, ""
        except Exception as e:
            print("Error:", e)
            return default_result, offsets, False, str(e)
