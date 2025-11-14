import cv2
import numpy as np
import onnxruntime as ort
import json
import os
import time


class RedTool:
    def __init__(self, onnx_file="weights/tran_nhua_2.onnx"):
        cpu_count = os.cpu_count() or 8
        optimal_threads = min(4, cpu_count)
        
        sess_options = ort.SessionOptions()
        sess_options.intra_op_num_threads = optimal_threads
        sess_options.inter_op_num_threads = 2
        sess_options.execution_mode = ort.ExecutionMode.ORT_PARALLEL
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        sess_options.enable_mem_pattern = True
        sess_options.enable_cpu_mem_arena = True
        sess_options.enable_mem_reuse = True
        
        providers = ['CPUExecutionProvider']
        provider_options = {}
        
        try:
            if 'RKNNExecutionProvider' in ort.get_available_providers():
                providers.insert(0, 'RKNNExecutionProvider')
                provider_options['RKNNExecutionProvider'] = {'device_id': '0'}
        except:
            pass
        
        self.session = ort.InferenceSession(
            onnx_file, 
            providers=providers, 
            sess_options=sess_options,
            provider_options=provider_options if provider_options else None
        )
        input_shape = self.session.get_inputs()[0].shape
        self.input_size = (input_shape[3], input_shape[2])
        self.input_name = self.session.get_inputs()[0].name
        self.output_names = [output.name for output in self.session.get_outputs()]

    def preprocess(self, image):
        image_resized = cv2.resize(image, self.input_size, interpolation=cv2.INTER_LINEAR)
        image_chw = np.transpose(image_resized, (2, 0, 1))
        image_batch = np.expand_dims(image_chw, axis=0).astype(np.float32, copy=False)
        return image_batch

    def get_gradcam(self, original_image, feature_map):
        weights = np.mean(feature_map, axis=(1, 2))
        cam = np.sum(weights[:, None, None] * feature_map, axis=0)
        cam = (cam - np.min(cam)) / (np.max(cam) - np.min(cam) + 1e-8)
        cam = cv2.resize(cam, (original_image.shape[1], original_image.shape[0]))
        cam_uint8 = np.uint8(255 * cam)
        if len(cam_uint8.shape) > 2:
            cam_uint8 = cam_uint8[:, :, 0]
        heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)
        return cv2.addWeighted(original_image, 0.7, heatmap, 0.3, 0)

    def draw_feature_map(self, image, feature_map):
        gradcam_result = self.get_gradcam(image, feature_map)
        return gradcam_result

    def predict(self, image):
        input_tensor = self.preprocess(image)
        outputs = self.session.run(self.output_names, {self.input_name: input_tensor})
        logits_masks = outputs[0]
        output_classifications = outputs[1]
        feature_map = outputs[2]
        prob_masks = 1.0 / (1.0 + np.exp(-logits_masks))
        exp_outputs = np.exp(output_classifications - np.max(output_classifications, axis=1, keepdims=True))
        class_probs = exp_outputs / np.sum(exp_outputs, axis=1, keepdims=True)
        class_predictions = np.argmax(class_probs, axis=1)
        score_predictions = np.max(class_probs, axis=1)

        return {
            "prob_masks": prob_masks,
            "class_predictions": class_predictions,
            "score_predictions": score_predictions,
            "feature_map": feature_map,
        }

    def postprocess(self, model_output, original_image_size, threshold=0.5):
        prob_masks = model_output["prob_masks"]
        pred_masks = prob_masks.squeeze(0).squeeze(0)
        pred_masks = cv2.resize(
            pred_masks, original_image_size, interpolation=cv2.INTER_LINEAR
        )
        pred_masks = cv2.GaussianBlur(pred_masks, (3, 3), 0)
        pred_masks = (pred_masks > threshold).astype(np.uint8)
        return pred_masks

    def mask_to_polygons(self, mask, min_area=100):
        polygons = []
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        for contour in contours:
            area_contour = cv2.contourArea(contour)
            if area_contour < min_area:
                continue
            contour_2d = contour.reshape(-1, 2)
            x_min = int(np.min(contour_2d[:, 0]))
            y_min = int(np.min(contour_2d[:, 1]))
            x_max = int(np.max(contour_2d[:, 0]))
            y_max = int(np.max(contour_2d[:, 1]))
            temp_mask = np.zeros(mask.shape, dtype=np.uint8)
            cv2.fillPoly(temp_mask, [contour], 1)
            area = cv2.countNonZero(cv2.bitwise_and(temp_mask, mask))
            if len(contour) >= 3 and area >= min_area and area / area_contour >= 0.8:
                polygons.append(
                    {
                        "polygon": contour_2d.tolist(),
                        "area": int(area),
                        "box": [x_min, y_min, x_max, y_max],
                    }
                )
        return polygons

    def draw_polygons(self, image, polygons, alpha=0.5):
        if not polygons:
            return image
        overlay = image.copy()
        color = (0, 0, 255)
        for poly_data in polygons:
            polygon = np.array(poly_data["polygon"], dtype=np.int32)
            box = poly_data["box"]
            area = poly_data["area"]
            cv2.fillPoly(overlay, [polygon], color)
            cv2.polylines(overlay, [polygon], True, color, 2)
            cv2.rectangle(overlay, (box[0], box[1]), (box[2], box[3]), color, 2)
            cv2.putText(
                overlay,
                f"NG: {area}",
                (box[0], box[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )
        return cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0)

    def predict_image(self, image, draw_image, mask_threshold=0.5, min_area=100):
        original_image_size = (image.shape[1], image.shape[0])
        model_output = self.predict(image)
        mask = self.postprocess(model_output, original_image_size, mask_threshold)
        polygons = self.mask_to_polygons(mask, min_area)
        vis = self.draw_polygons(draw_image, polygons)
        status = len(polygons) == 0
        message = "OK" if status else "NG"
        return status, message, vis

    def close(self):
        del self.session


import glob
import os

if __name__ == "__main__":
    red_tool = RedTool("models/burr.onnx")
    PATH_FOLDER = "C:/Users/AI PE/Desktop/New folder (3)/burr"
    OUTPUT_FOLDER = "C:/Users/AI PE/Desktop/New folder (3)/burr_output"
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    for path in glob.glob(os.path.join(PATH_FOLDER, "*.jpg")):
        image = cv2.imread(path)
        status, message, image = red_tool.predict_image(image, image, 0.5, 50)
        print(status, message, path)
        if status:
            cv2.imwrite(os.path.join(OUTPUT_FOLDER, os.path.basename(path)), image)
        # else:
        #     print(status, message, path)
