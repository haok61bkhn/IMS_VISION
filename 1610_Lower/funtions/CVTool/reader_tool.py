import os
import cv2
from .preprocess_tool import PreprocessTool
from .ReaderTool.src import (
    TextDetector,
    DirectionClassifier,
    TextRecognizer,
    sort_polygon,
    crop_image,
)
import numpy

class ReaderTool(PreprocessTool):
    name = "processor.ReaderTool"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["Image", "ReaderToolOutput"]
    properties = {}

    def __init__(self):
        super().__init__()
        self.readertoolid = "ReaderTool"

    def load_model(self):
        # try:
            weight_path = self.id2path[self.readertoolid]
            print("Load model weight path:", weight_path)
            detection_model_path = os.path.join(weight_path, "text_detection.onnx")
            classification_model_path = os.path.join(
                weight_path, "text_direction.onnx"
            )
            recognition_model_path = os.path.join(weight_path, "text_recognition.onnx")
            self.text_detector = TextDetector(detection_model_path)
            self.direction_classifier = DirectionClassifier(classification_model_path)
            self.text_recognizer = TextRecognizer(recognition_model_path)
            return True
        # except Exception as e:
        #     print("Load model error:", e)
        #     return False

    def predict(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        points = self.text_detector(image)
        points = sort_polygon(list(points))
        cropped_images = [crop_image(image, x) for x in points]
        cropped_images, angles = self.direction_classifier(cropped_images)
        results, confidences = self.text_recognizer(cropped_images)
        return results, confidences, points

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "ReaderToolOutput": [],
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            default_result["Image"] = image.copy()
            image = self.convert_color(image, self.color_space)
            results, confidences, points = self.predict(image)
            for result, confidence, point in zip(results, confidences, points):
                if result == "":
                    continue
                scores = [int(x * 100) for x in confidence]
                point = [list(x) for x in numpy.array(point, dtype=numpy.int32)]
                default_result["ReaderToolOutput"].append(
                    {"text": result, "scores": scores, "points": point}
                )
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
