import os
import cv2
import onnxruntime
import json
import numpy as np
from .preprocess_tool import PreprocessTool
import traceback

class BlueTool(PreprocessTool):
    name = "processor.BlueTool"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["Image", "BlueToolOutput", "BlueToolID", "ExportData"]
    properties = {
        "properties/bluetoolid": {"bluetoolid": str},
        "properties/load_threshold": {"load_threshold": int},
    }

    def __init__(self):
        super().__init__()

    def load_model(self):
        try:
            self.onnx_file = os.path.join(self.id2path[self.bluetoolid], "model.onnx")
            self.config_file = os.path.join(
                self.id2path[self.bluetoolid], "train_config.json"
            )
            with open(self.config_file) as f:
                config = json.load(f)
            self.image_size = config["model"]["image_size"]
            self.class_names = config["dataset"]["class_names"]
            self.threshold = config["training"]["test_threshold"]
            self.input_shape = (self.image_size, self.image_size)
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            self.session = onnxruntime.InferenceSession(
                self.onnx_file, providers=providers
            )
            self.input_names = [input.name for input in self.session.get_inputs()]
            self.output_names = [output.name for output in self.session.get_outputs()]
            return True
        except Exception as e:
            traceback.print_exc()
            print("Load model error:", e)
            return False

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        img = cv2.resize(image, self.input_shape[::-1])
        img = img.astype(np.float32) / 255.0
        return img.transpose(2, 0, 1)[np.newaxis, :]

    def detect_image(self, image: np.ndarray):
        orig_h, orig_w = image.shape[:2]
        image = cv2.resize(image, (self.image_size, self.image_size))
        h, w = image.shape[:2]
        orig_size = np.array([[h, w]], dtype=np.int64)
        preprocess_image = self.preprocess(image)
        outputs = self.session.run(
            None, {"images": preprocess_image, "orig_target_sizes": orig_size}
        )
        labels, boxes, scores = outputs
        output = []
        scale_w = orig_w / self.image_size
        scale_h = orig_h / self.image_size
        class_boxes = {}
        class_scores = {}
        class_indices = {}
        for i, (label, box, score) in enumerate(zip(labels[0], boxes[0], scores[0])):
            if score > self.threshold:
                x1, y1, x2, y2 = box
                x1 = int(x1 * scale_w)
                y1 = int(y1 * scale_h)
                x2 = int(x2 * scale_w)
                y2 = int(y2 * scale_h)

                class_name = self.class_names[label]
                if class_name not in class_boxes:
                    class_boxes[class_name] = []
                    class_scores[class_name] = []
                    class_indices[class_name] = []
                class_boxes[class_name].append([x1, y1, x2, y2])
                class_scores[class_name].append(score)
                class_indices[class_name].append(i)
        for class_name in class_boxes:
            boxes = np.array(class_boxes[class_name])
            scores = np.array(class_scores[class_name])
            keep_indices = cv2.dnn.NMSBoxes(
                boxes.tolist(), scores.tolist(), self.threshold, 0.45
            )
            if len(keep_indices) > 0:
                if isinstance(keep_indices, tuple):
                    keep_indices = keep_indices[0]
                for idx in keep_indices:
                    box = boxes[idx]
                    output.append(
                        {
                            "box": [
                                max(int(box[0]), 0),
                                max(int(box[1]), 0),
                                min(int(box[2]), orig_w),
                                min(int(box[3]), orig_h),
                            ],
                            "class_name": class_name,
                            "score": round(float(scores[idx]), 2),
                        }
                    )
        return output

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "BlueToolOutput": None,
            "BlueToolID": self.bluetoolid,
            "ExportData": True,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                return default_result, offsets, False, "Image is None"
            default_result["Image"] = image.copy()
            image = self.convert_color(image, self.color_space)
            dets = self.detect_image(image)
            default_result["BlueToolOutput"] = [
                {
                    "class_name": det["class_name"],
                    "score": int(det["score"] * 100),
                    "box": [int(x) for x in det["box"]],
                }
                for det in dets
                if det["score"] * 100 > self.load_threshold
            ]
            return default_result, offsets, True, ""
        except Exception as e:
            traceback.print_exc()
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
