from .preprocess_tool import PreprocessTool


class FinalBooleanTool(PreprocessTool):
    name = "processor.FinalBoolean"
    color_space = "all"
    input_settings = ["status"]
    output_settings = ["Status"]
    properties = {}

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        default_result = {"Status": False}
        try:
            if "status" in params:
                default_result["Status"] = params["status"]
            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
