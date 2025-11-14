from .preprocess_tool import PreprocessTool
import cv2
import numpy as np
import onnxruntime
import os
import json


class RedTool(PreprocessTool):
    name = "processor.RedTool"
    color_space = "bgr"
    input_settings = ["image"]
    output_settings = ["Image", "RedToolOutput", "RedToolID", "ExportData"]
    properties = {
        "properties/redtoolid": {"redtoolid": str},
        "properties/load_minarea": {"load_minarea": int},
    }

    def __init__(self):
        super().__init__()

    def load_model(self):
        try:
            self.onnx_file = os.path.join(self.id2path[self.redtoolid], "model.onnx")
            self.config_file = os.path.join(
                self.id2path[self.redtoolid], "train_config.json"
            )
            self.class_names = ["NG", "OK"]
            self.test_threshold = json.load(open(self.config_file, "r"))[
                "training"
            ].get("test_threshold", 0.5)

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
                            "class_name": "NG",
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
        outputs = self.ort_session.run(None, {input_name: input_tensor})

        logits_masks = outputs[0]
        output_classifications = outputs[1]
        prob_masks = 1.0 / (1.0 + np.exp(-logits_masks))
        exp_outputs = np.exp(output_classifications)
        class_probs = exp_outputs / np.sum(exp_outputs, axis=1, keepdims=True)
        class_predictions = np.argmax(class_probs, axis=1)
        score_predictions = np.max(class_probs, axis=1)

        return {
            "prob_masks": prob_masks,
            "class_predictions": class_predictions,
            "score_predictions": score_predictions,
        }

    def postprocess(self, model_output, original_image_size, threshold=0.5):
        prob_masks = model_output["prob_masks"]
        pred_masks = (prob_masks > threshold).astype(np.uint8)
        pred_masks = pred_masks.squeeze(0).squeeze(0)
        pred_masks = cv2.resize(
            pred_masks, original_image_size, interpolation=cv2.INTER_LINEAR
        )
        kernel_size = 3
        pred_masks = cv2.GaussianBlur(pred_masks, (kernel_size, kernel_size), 0)
        pred_masks = (pred_masks > 0.5).astype(np.uint8)

        return pred_masks

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "Image": None,
            "RedToolOutput": None,
            "RedToolID": self.redtoolid,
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
            original_image_size = (image.shape[1], image.shape[0])
            model_output = self.predict(image)
            mask = self.postprocess(model_output, original_image_size, self.test_threshold)
            polygons = self.mask_to_polygons(mask, self.load_minarea)
            class_pred = model_output["class_predictions"][0]
            score_pred = model_output["score_predictions"][0]
            class_name = self.class_names[class_pred]
            default_result["RedToolOutput"] = {
                "polygons": polygons,
                "class_name": class_name,
                "score": int(float(score_pred) * 100),
            }
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            print("Process image error:", e)
            return default_result, offsets, False, str(e)
