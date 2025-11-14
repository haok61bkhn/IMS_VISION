from .preprocess_tool import PreprocessTool


class FilterBlueTool(PreprocessTool):
    name = "processor.FilterBlueTool"
    color_space = "all"
    input_settings = ["image", "bluetooloutput", "bluetoolid"]
    output_settings = ["image", "BlueToolOutput", "Status", "ExportData"]
    properties = {
        # "properties/bluetooloutput": {"bluetooloutput": str},
        "properties/bluetoolid": {"bluetoolid": str},
        "properties/classname": {"classname": str},
        "properties/threshold": {"threshold": float},
        "properties/num_objects": {"num_objects": int},
        "properties/object_index": {"object_index": int},
        "properties/padding": {"padding": int},
    }

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        image = None
        default_result = {
            "image": None,
            "BlueToolOutput": None,
            "Status": False,
            "ExportData": True,
        }
        self.name = self.bluetoolid + " Tool"
        try:
            if "image" in params:
                image = params["image"]

            if image is None:
                status = False
                message = "Image is None"
                return default_result, offsets, status, message
            image = self.convert_color(image, self.color_space)
            height, width = image.shape[:2]
            padding = self.padding
            message = ""
            output_filter = []
            for det in params["bluetooloutput"]:
                if (
                    det["class_name"] == self.classname
                    and det["score"] > self.threshold
                ):
                    output_filter.append(det)
            if len(output_filter) == self.num_objects:
                object_index = self.object_index - 1
                if self.num_objects == 0:
                    default_result["image"] = image
                    default_result["Status"] = True
                    return (
                        default_result,
                        offsets,
                        default_result["Status"],
                        message,
                    )
                if object_index < 0 or object_index >= len(output_filter):
                    default_result["Status"] = False
                    message = f"{len(output_filter)} objects at {self.name}"
                else:

                    output_filter = sorted(
                        output_filter, key=lambda x: (x["box"][1], x["box"][0])
                    )
                    default_result["BlueToolOutput"] = output_filter[object_index]
                    box = output_filter[object_index]["box"]
                    x1, y1, x2, y2 = box
                    x1 = max(x1 - padding, 0)
                    y1 = max(y1 - padding, 0)
                    x2 = min(x2 + padding, width)
                    y2 = min(y2 + padding, height)
                    crop_image = image[y1:y2, x1:x2].copy()
                    default_result["image"] = crop_image
                    default_result["Status"] = True
            else:
                default_result["Status"] = False
                message = f"{len(output_filter)} of {self.classname} is not equal {self.num_objects} at {self.name}"
            return default_result, offsets, default_result["Status"], message
        except Exception as e:
            return default_result, offsets, False, str(e) + f" at {self.name}"
