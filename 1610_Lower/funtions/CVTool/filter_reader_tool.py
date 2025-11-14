from .preprocess_tool import PreprocessTool
import cv2
import numpy as np


class FilterReaderTool(PreprocessTool):
    name = "processor.FilterReaderTool"
    color_space = "all"
    input_settings = ["image", "readertooloutput", "textmatching"]
    output_settings = ["image", "ReaderToolOutput", "Status", "ExportData"]
    properties = {
        # "properties/readertooloutput": {"readertooloutput": str},
        "properties/text_threshold": {"text_threshold": int},
        "properties/text_index": {"text_index": int},
        "properties/char_threshold": {"char_threshold": int},
        "properties/textmatching": {"textmatching": str},
        "name": {"name": str},
    }

    def __init__(self):
        super().__init__()

    def check_text_and_regex(self, text: str, pattern: str) -> bool:
        if not pattern:
            return True
        if len(pattern) != len(text):
            return False
        for char, pattern in zip(text, pattern):
            if char != pattern and pattern != "*":
                return False
        return True

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
            "ReaderToolOutput": [],
            "Status": False,
            "ExportData": True,
        }
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None at {self.name}"
                return default_result, offsets, False, message
            image = self.convert_color(image, self.color_space)
            if "textmatching" in params:
                self.textmatching = params["textmatching"]
            message = ""
            outputfilter = []
            for res in params["readertooloutput"]:
                s = ""
                scores = []
                for text, score in zip(res["text"], res["scores"]):
                    if score >= self.char_threshold:
                        s += text
                        scores.append(score)
                text_score = int(sum(scores) / len(scores))
                if s and text_score >= self.text_threshold:
                    outputfilter.append(
                        {"text": s, "scores": scores, "points": res["points"]}
                    )
            if len(outputfilter) >= self.text_index and self.check_text_and_regex(
                outputfilter[self.text_index - 1]["text"], self.textmatching
            ):
                points = np.array(outputfilter[self.text_index - 1]["points"], dtype=np.int32)
                x, y, w, h = cv2.boundingRect(points)
                default_result["image"] = image[y : y + h, x : x + w]
                default_result["ReaderToolOutput"] = outputfilter
                default_result["Status"] = True
            else:
                default_result["Status"] = False
                default_result["image"] = None
                message = f"No match text {self.textmatching} at {self.name}"

            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            return default_result, offsets, False, str(e) + f" at {self.name}"
