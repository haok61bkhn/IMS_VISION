import os
import cv2
import onnxruntime
import json
import numpy as np


class GreenTool:

    def __init__(self, model_path):
        self.image_size = (224, 224)
        self.input_mean = [0.485, 0.456, 0.406]
        self.input_std = [0.229, 0.224, 0.225]
        self.class_names = ["NG", "OK"]
        self.load_model(model_path)

    def preprocess_image(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)  # Convert to RGB
        resized_image = cv2.resize(image, self.image_size)
        normalized_image = resized_image / 255.0  # Scale pixel values to [0, 1]
        normalized_image = (normalized_image - self.input_mean) / self.input_std
        chw_image = np.transpose(normalized_image, (2, 0, 1))
        input_tensor = chw_image.astype(np.float32)
        input_tensor = np.expand_dims(input_tensor, axis=0)
        return input_tensor

    def get_heatmap(self, image, outputs, intensity=0.6):
        try:
            feature_map = outputs[0][0]
            cam = np.mean(feature_map, axis=0)
            cam = np.maximum(cam, 0)
            cam = cam / cam.max()
            cam[cam < 0.5] = 0
            # Resize CAM lên kích thước ảnh gốc
            cam = cv2.resize(cam, (image.shape[1], image.shape[0]))
            heatmap = cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET)
            overlay = cv2.addWeighted(image, 1 - intensity, heatmap, intensity, 0)

            return overlay
        except Exception as e:
            print("Cannot generate CAM:", e)
            return image

    def load_model(self, model_path):
        try:
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            self.ort_session = onnxruntime.InferenceSession(
                model_path, providers=providers
            )
            return True
        except Exception as e:
            print("Load model error:", e)
            return None

    def softmax(self, x):
        return np.exp(x) / np.sum(np.exp(x))

    def predict_image(self, image, threshold=0.8):
        data = self.preprocess_image(image)
        result = self.ort_session.run(None, {"input": data})
        heatmap = self.get_heatmap(image, result)
        result = self.softmax(result[1])[0]
        max_index = np.argmax(result)
        class_name = self.class_names[max_index]
        score = int(float(result[max_index]) * 100)
        status = class_name == "OK" and score > threshold * 100
        if not status:
            status = class_name == "NG" and score < threshold * 100
        message = "OK" if status else "NG"
        return status, message, heatmap

    def close(self):
        del self.ort_session


import glob

if __name__ == "__main__":
    DATA_DIR = "C:/Users/AI PE/Desktop/New folder (3)/2025_11_06/NG/0"
    OUTPUT_DIR = "heatmap"
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for image_path in glob.glob(os.path.join(DATA_DIR, "*.jpg")):
        image = cv2.imread(image_path)
        green_tool = GreenTool("models/big_error.onnx")
        heatmap = green_tool.get_heatmap(image)
        cv2.imwrite(os.path.join(OUTPUT_DIR, os.path.basename(image_path)), heatmap)
        status, message, image = green_tool.predict_image(image, 0.8)
        print(status, message)
