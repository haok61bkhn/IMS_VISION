from .preprocess_tool import PreprocessTool


class FilterGreenTool(PreprocessTool):
    name = "processor.FilterGreenTool"
    color_space = "all"
    input_settings = ["image", "greentooloutput", "greentoolid"]
    output_settings = ["image", "GreenToolOutput", "Status", "ExportData"]
    properties = {
        # "properties/greentooloutput": {"greentooloutput": str},
        "properties/greentoolid": {"greentoolid": str},
        "properties/classname": {"classname": str},
        "properties/threshold": {"threshold": float},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
            "GreenToolOutput": None,
            "Status": False,
            "ExportData": True,
        }
        self.name = self.greentoolid + " Tool"
        try:
            if "image" in params:
                image = params["image"]
            if image is None:
                message = "Image is None at {self.name}"
                return default_result, offsets, False, message
            image = self.convert_color(image, self.color_space)
            pred_class = params["greentooloutput"]["class_name"]
            pred_score = params["greentooloutput"]["score"]
            message = ""
            if pred_score > self.threshold and pred_class == self.classname:
                default_result["image"] = image
                outputfilter = params["greentooloutput"]
                default_result["GreenToolOutput"] = outputfilter
                default_result["Status"] = True
            else:
                default_result["Status"] = False
                default_result["image"] = None
                message = f"[{pred_class} {pred_score}] at {self.name}"

            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            return default_result, offsets, False, str(e) + f" at {self.name}"
