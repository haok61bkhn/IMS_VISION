from .preprocess_tool import PreprocessTool
import cv2
import numpy as np
import onnxruntime
import os
import json


class SegTool(PreprocessTool):
    name = "processor.SegTool"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["Image", "SegToolOutput", "SegToolID", "ExportData"]
    properties = {
        "properties/segtoolid": {"segtoolid": str},
        "properties/load_minarea": {"load_minarea": int},
    }

    def __init__(self):
        super().__init__()

    def load_model(self):
        try:
            print("Load model", self.id2path[self.segtoolid])
            self.onnx_file = os.path.join(self.id2path[self.segtoolid], "model.onnx")
            self.config_file = os.path.join(
                self.id2path[self.segtoolid], "train_config.json"
            )
            self.class_names = json.load(open(self.config_file, "r"))["dataset"][
                "class_names"
            ]
            self.class_map = {
                i + 1: class_name for i, class_name in enumerate(self.class_names)
            }
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            self.ort_session = onnxruntime.InferenceSession(
                self.onnx_file, providers=providers
            )
            input_shape = self.ort_session.get_inputs()[0].shape
            self.input_size = (input_shape[3], input_shape[2])
            return True
        except Exception as e:
            print("Load model error:", e)
            return False

    def mask_to_polygons(self, mask, min_area=1000):
        polygons = []
        for class_id in range(1, len(self.class_names) + 1):
            binary_mask = (mask == class_id).astype(np.uint8)
            contours, _ = cv2.findContours(
                binary_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
            )
            for contour in contours:
                polygon = contour.reshape(-1, 2).tolist()
                temp_mask = np.zeros_like(binary_mask)
                cv2.fillPoly(temp_mask, [contour], 1)
                area = cv2.countNonZero(cv2.bitwise_and(temp_mask, binary_mask))
                area_contour = cv2.contourArea(contour)
                x_min = int(np.min(contour[:, :, 0]))
                y_min = int(np.min(contour[:, :, 1]))
                x_max = int(np.max(contour[:, :, 0]))
                y_max = int(np.max(contour[:, :, 1]))
                if (
                    len(polygon) >= 3
                    and area >= min_area
                    and area / area_contour >= 0.8
                ):
                    polygons.append(
                        {
                            "class_name": self.class_names[class_id - 1],
                            "polygon": polygon,
                            "area": area,
                            "box": [int(x_min), int(y_min), int(x_max), int(y_max)],
                        }
                    )
        return polygons
    
    def preprocess(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image_resized = cv2.resize(image, self.input_size)
        image_chw = np.transpose(image_resized, (2, 0, 1))
        image_batch = np.expand_dims(image_chw, axis=0).astype(np.float32)
        return image_batch
    def predict(self, image):
        input_tensor = self.preprocess(image)
        input_name = self.ort_session.get_inputs()[0].name
        output = self.ort_session.run(None, {input_name: input_tensor})[0]
        return output

    def postprocess(self, model_output, original_image_size, threshold=0.5):
        max_probs = np.max(model_output, axis=1)[0]
        below_threshold = max_probs < threshold
        model_output = np.argmax(model_output, axis=1)[0]
        model_output[below_threshold] = 0
        model_output = model_output.astype(np.uint8)
        kernel_size = 3
        model_output = cv2.GaussianBlur(model_output, (kernel_size, kernel_size), 0)
        model_output = cv2.resize(
            model_output, (original_image_size[1], original_image_size[0]), interpolation=cv2.INTER_LINEAR
        )
        return model_output

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "SegToolOutput": None,
            "SegToolID": self.segtoolid,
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
            model_output = self.predict(image)
            mask = self.postprocess(model_output, image.shape[:2])
            polygons = self.mask_to_polygons(mask, self.load_minarea)
            default_result["SegToolOutput"] = polygons
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
