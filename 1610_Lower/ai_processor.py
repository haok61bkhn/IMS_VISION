from funtions.red_tool import RedTool
from funtions.green_tool import GreenTool
import cv2
import os
class AIProcessor:
    def __init__(self, model1, model2):
        self.burr_predictor = RedTool(model1) 
        self.big_error_predictor = RedTool(model2)
        test_image_path = "images/test.jpg"
        if os.path.exists(test_image_path):
            image = cv2.imread(test_image_path)
            draw_image = image.copy()
            self.predict_image(image, draw_image, 100)

    def predict_image(self, image, draw_crop, min_area=50):
        status, message, draw_crop = self.big_error_predictor.predict_image(
            image.copy(), draw_crop, min_area=min_area
        )
        if status:
            status, message, draw_crop = self.burr_predictor.predict_image(
                image.copy(), draw_crop, min_area=min_area
            )
        return status, message, draw_crop

    def close(self):
        self.burr_predictor.close()
        self.big_error_predictor.close()
