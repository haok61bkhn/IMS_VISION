import cv2
import numpy as np
import onnxruntime as ort
import json
import os


class RedTool:
    def __init__(self, onnx_file="weights/tran_nhua_2.onnx"):
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        self.session = ort.InferenceSession(onnx_file, providers=providers)
        input_shape = self.session.get_inputs()[0].shape
        self.input_size = (input_shape[3], input_shape[2])

    def preprocess(self, image):
        image_resized = cv2.resize(image, self.input_size)
        image_chw = np.transpose(image_resized, (2, 0, 1))
        image_batch = np.expand_dims(image_chw, axis=0).astype(np.float32)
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
        input_name = self.session.get_inputs()[0].name
        outputs = self.session.run(None, {input_name: input_tensor})
        logits_masks = outputs[0]
        output_classifications = outputs[1]
        feature_map = outputs[2]
        prob_masks = 1.0 / (1.0 + np.exp(-logits_masks))
        exp_outputs = np.exp(output_classifications)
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
        pred_masks = (prob_masks > threshold).astype(np.uint8)
        pred_masks = pred_masks.squeeze(0).squeeze(0)
        pred_masks = cv2.resize(
            pred_masks, original_image_size, interpolation=cv2.INTER_LINEAR
        )
        kernel_size = 3
        pred_masks = cv2.GaussianBlur(pred_masks, (kernel_size, kernel_size), 0)
        pred_masks = (pred_masks > 0.5).astype(np.uint8)

        return pred_masks

    def mask_to_polygons(self, mask, min_area=100):
        polygons = []
        binary_mask = (mask > 0).astype(np.uint8)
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
            if len(polygon) >= 3 and area >= min_area and area / area_contour >= 0.8:
                polygons.append(
                    {
                        "polygon": polygon,
                        "area": area,
                        "box": [int(x_min), int(y_min), int(x_max), int(y_max)],
                    }
                )
        return polygons

    def draw_polygons(self, image, polygons, alpha=0.5):
        overlay = image.copy()

        for poly_data in polygons:
            polygon = poly_data["polygon"]
            box = poly_data["box"]
            area = poly_data["area"]
            color = (0, 0, 255)
            cv2.fillPoly(overlay, [np.array(polygon, dtype=np.int32)], color)
            cv2.polylines(overlay, [np.array(polygon, dtype=np.int32)], True, color, 2)
            cv2.rectangle(overlay, (box[0], box[1]), (box[2], box[3]), color, 2)
            text = f"NG: {area}"
            cv2.putText(
                overlay,
                text,
                (box[0], box[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )

        output = cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0)
        return output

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
