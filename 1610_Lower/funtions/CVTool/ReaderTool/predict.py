from .src import (
    TextDetector,
    DirectionClassifier,
    TextRecognizer,
    sort_polygon,
    crop_image,
)

import cv2
import numpy
import os

class ReaderToolPredictor:
    def __init__(
        self,
        tool_dir="weights/reader_tool",
    ):
        detection_model_path = os.path.join(tool_dir, "text_detection.onnx")
        classification_model_path = os.path.join(tool_dir, "text_direction.onnx")
        recognition_model_path = os.path.join(tool_dir, "text_recognition.onnx")
        self.text_detector = TextDetector(detection_model_path)
        self.direction_classifier = DirectionClassifier(classification_model_path)
        self.text_recognizer = TextRecognizer(recognition_model_path)

    def draw_result(self, image, results, points):
        for point in points:
            point = numpy.array(point, dtype=numpy.int32)
            cv2.polylines(image, [point], True, (0, 255, 0), 2)
        for i, result in enumerate(results):
            point = points[i]
            x, y, w, h = cv2.boundingRect(point)
            image = cv2.putText(
                image,
                result,
                (int(x), int(y - 2)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (200, 200, 0),
                1,
                cv2.LINE_AA,
            )
        return image

    def predict(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        points = self.text_detector(image)
        points = sort_polygon(list(points))
        cropped_images = [crop_image(image, x) for x in points]
        cropped_images, angles = self.direction_classifier(cropped_images)
        results, confidences = self.text_recognizer(cropped_images)
        return results, confidences, points

    def demo_image(self, image):
        results, confidences, points = self.predict(image)
        result_text = ""
        for i, result in enumerate(results):
            if result == "":
                continue
            confidence = float(sum(confidences[i]) / len(confidences[i]))
            result_text += (
                "text: " + result + " score: " + str(int(confidence * 100)) + ", "
            )
        if len(result_text) > 0:
            result_text = result_text[:-2]
        image = self.draw_result(image, results, points)
        return result_text, image

    def predict_image(self, image, data=None):
        results, confidences, points = self.predict(image)
        output = {"reader_output": []}
        for result, confidence, point in zip(results, confidences, points):
            if result == "":
                continue
            scores = [int(x * 100) for x in confidence]
            point = [list(x) for x in numpy.array(point, dtype=numpy.int32)]
            output["reader_output"].append(
                {"text": result, "scores": scores, "points": point}
            )
        return str(output)

    def close(self):
        self.text_detector.close()
        self.direction_classifier.close()
        self.text_recognizer.close()
