from .preprocess_tool import PreprocessTool


class MatchBooleanTool(PreprocessTool):
    name = "processor.MatchBoolean"
    color_space = "all"
    input_settings = ["status1", "status2"]
    output_settings = ["Status"]
    properties = {}

    def __init__(self):
        super().__init__()

    def process_image(self, params):
        offsets = None
        default_result = {"Status": False}
        try:
            status1 = params.get("status1", False)
            status2 = params.get("status2", False)

            if status1 and status2:
                default_result["Status"] = True
            else:
                default_result["Status"] = False

            message = ""
            return default_result, offsets, True, message
        except Exception as e:
            return default_result, offsets, False, str(e)
