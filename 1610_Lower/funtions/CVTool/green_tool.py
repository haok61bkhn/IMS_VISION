import os
import cv2
import onnxruntime
import json
import numpy as np
from .preprocess_tool import PreprocessTool


class GreenTool(PreprocessTool):
    name = "processor.GreenTool"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["Image", "GreenToolOutput", "GreenToolID", "ExportData"]
    properties = {
        "properties/greentoolid": {"greentoolid": str},
    }

    def __init__(self):
        super().__init__()
        self.image_size = (224, 224)
        self.input_mean = [0.485, 0.456, 0.406]
        self.input_std = [0.229, 0.224, 0.225]

    def preprocess_image(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)  # Convert to RGB
        resized_image = cv2.resize(image, self.image_size)
        normalized_image = resized_image / 255.0  # Scale pixel values to [0, 1]
        normalized_image = (normalized_image - self.input_mean) / self.input_std
        chw_image = np.transpose(normalized_image, (2, 0, 1))
        input_tensor = chw_image.astype(np.float32)
        input_tensor = np.expand_dims(input_tensor, axis=0)
        return input_tensor

    def load_model(self):
        try:
            self.onnx_file = os.path.join(self.id2path[self.greentoolid], "model.onnx")
            self.config_file = os.path.join(
                self.id2path[self.greentoolid], "train_config.json"
            )
            self.class_map = json.load(open(self.config_file, "r"))["dataset"][
                "class_map"
            ]
            self.class_names = list(self.class_map.keys())
            self.class_id_to_name = {v: k for k, v in self.class_map.items()}
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            self.ort_session = onnxruntime.InferenceSession(
                self.onnx_file, providers=providers
            )
            return True
        except Exception as e:
            print("Load model error:", e)
            return False

    def softmax(self, x):
        return np.exp(x) / np.sum(np.exp(x))

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "GreenToolOutput": None,
            "GreenToolID": self.greentoolid,
            "ExportData": True,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None"
                return default_result, offsets, False, message
            default_result["Image"] = image.copy()
            image = self.convert_color(image, self.color_space)
            data = self.preprocess_image(image)
            result = self.ort_session.run(None, {"input": data})
            result = self.softmax(result[1])[0]
            max_index = np.argmax(result)
            class_name = self.class_id_to_name[max_index]
            score = int(float(result[max_index]) * 100)
            default_result["GreenToolOutput"] = {
                "class_name": class_name,
                "score": score,
            }
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
