from .CVTool import (
    CropTool,
    ResizeTool,
    RotateTool,
    FlipTool,
    BlurTool,
    FindContourTool,
    ColorMaskerTool,
    GrayScaleTool,
    ThresholdTool,
    FindContourTool,
    FilterGreenTool,
    GreenTool,
    # QRTool,
    BlueTool,
    FilterBlueTool,
    ReaderTool,
    FilterReaderTool,
    ApplyMaskTool,
    InvertTool,
    RedTool,
    FilterRedTool,
    FilterFindContourTool,
    AlignTool,
    FinalBooleanTool,
    MatchBooleanTool,
)
import cv2
import numpy as np
import json
import os


class WorkflowProcessor:
    INPUT_NODES_TYPES = {
        "processor.Upload": "pipeline",
        "processor.LoadDataset": "register_dataset",
    }
    OUTPUT_NODES_TYPES = {
        "processor.RegisterData": "register_dataset",
        "processor.FinalBoolean": "pipeline",
    }

    REGISTER_DATASET_NODES_TYPES = {
        "processor.RegisterData": "register_dataset",
        "processor.ExportImage": "export_image",
    }
    TYPE_REGISTER_DATASET_NODES = {
        "processor.ExportImage": "",
        "processor.BlueTool": "Blue Dataset",
        "processor.FilterBlueTool": "",
        "processor.GreenTool": "Green Dataset",
        "processor.FilterGreenTool": "",
        "processor.ReaderTool": "Reader Dataset",
        "processor.FilterReaderTool": "",
        "processor.RedTool": "Red Dataset",
        "processor.FilterRedTool": "",
    }
    IGNORE_NODES_TYPES = {
        "processor.Display": "display",
        "processor.AIDisplay": "display",
        "processor.NumberInput": "input",
        "processor.TextInput": "input",
        "processor.NumberSlider": "input",
        "processor.BooleanInput": "input",
        "processor.ColorInput": "input",
    }
    NODE_TYPES = {
        "processor.Blur": BlurTool,
        "processor.Grayscale": GrayScaleTool,
        "processor.Threshold": ThresholdTool,
        "processor.Rotate": RotateTool,
        "processor.Crop": CropTool,
        "processor.Resize": ResizeTool,
        "processor.Flip": FlipTool,
        "processor.FindContourTool": FindContourTool,
        "processor.ColorMasker": ColorMaskerTool,
        "processor.FilterFindContourTool": FilterFindContourTool,
        "processor.FilterGreenTool": FilterGreenTool,
        "processor.ApplyMask": ApplyMaskTool,
        "processor.GreenTool": GreenTool,
        # "processor.QRTool": QRTool,
        "processor.BlueTool": BlueTool,
        "processor.FilterBlueTool": FilterBlueTool,
        "processor.ReaderTool": ReaderTool,
        "processor.FilterReaderTool": FilterReaderTool,
        "processor.Invert": InvertTool,
        "processor.RedTool": RedTool,
        "processor.FilterRedTool": FilterRedTool,
        "processor.AlignTool": AlignTool,
        "processor.FinalBoolean": FinalBooleanTool,
        "processor.MatchBoolean": MatchBooleanTool,
    }
    AI_NODES_TYPES = {
        "processor.GreenTool": GreenTool,
        "processor.BlueTool": BlueTool,
        "processor.ReaderTool": ReaderTool,
        "processor.RedTool": RedTool,
    }

    def __init__(self, workflow_dir):
        workflow_data_dir = os.path.join(workflow_dir, "workflow.json")
        with open(workflow_data_dir, "r") as f:
            self.workflow_data = json.load(f)
        tool_id2path_dir = os.path.join(workflow_dir, "tool_id_to_path.json")
        with open(tool_id2path_dir, "r") as f:
            self.id2path = json.load(f)
        for tool_id, tool_path in self.id2path.items():
            if tool_id not in ["ReaderTool", "QRTool"]:
                self.id2path[tool_id] = os.path.join(
                    workflow_dir, tool_path.split("/")[-1]
                )
        self.nodes = {}
        self.node_types = {}
        self.input_connections = {}
        self.input_nodes = []
        self.register_dataset_connections = {}
        self.id_output_nodes = []
        self.num_connections = {}
        self.all_ai_tools = []
        self.from_dataset = None
        self.mode = None
        self.tool_id = None
        self.runtime_tool = False
        self.load_connections()

    def init_nodes(self):
        for node_params in self.workflow_data["nodes"]:
            if not self.load_node(node_params):
                return False
        return True

    def check_workflow(self):
        for node_params in self.workflow_data["nodes"]:
            node_id = node_params["id"]
            node_type = node_params["type"]
            if node_type in self.IGNORE_NODES_TYPES:
                continue
            if node_type in self.NODE_TYPES or node_type in self.AI_NODES_TYPES:
                tool_id = None
                for key, value in node_params["attributes"].items():
                    if "toolid" in key:
                        tool_id = value
                if tool_id is not None:
                    self.all_ai_tools.append(
                        {"tool_id": tool_id, "tool_path": self.id2path[tool_id]}
                    )
                if self.num_connections[node_id] == 0:
                    self.id_output_nodes.append(node_id)
                    if node_params["attributes"]["name"] == "Final Boolean":
                        self.runtime_tool = True
                    else:
                        self.runtime_tool = False
                    self.tool_id = tool_id

                continue
            elif node_type in self.INPUT_NODES_TYPES:
                self.input_nodes.append((node_id, node_type))
                if node_type == "processor.LoadDataset":
                    self.from_dataset = node_params["attributes"][
                        "properties/load_datasetid"
                    ]

        if len(self.input_nodes) != 1:
            print("Input nodes error:", self.input_nodes)
            return False
        if len(self.id_output_nodes) != 1:
            print("Output nodes error:", self.id_output_nodes)
            return False
        self.mode = self.INPUT_NODES_TYPES[self.input_nodes[0][1]]
        return True

    def check_register_dataset(self):
        if not self.check_workflow():
            return False, "Check Workflow Error"
        if self.mode != "register_dataset" or self.from_dataset is None:
            return False, "Mode or From Dataset Error"
        id_output_node = self.id_output_nodes[0]
        if id_output_node not in self.register_dataset_connections:
            return False, "Output Node Not in Register Dataset Connections"
        id_register_dataset_node = id_output_node
        last_id_register_dataset_node = id_output_node
        while id_register_dataset_node in self.register_dataset_connections:
            last_id_register_dataset_node = id_register_dataset_node
            id_register_dataset_node = self.register_dataset_connections[
                id_register_dataset_node
            ]

        if (
            self.node_types[last_id_register_dataset_node]
            not in self.TYPE_REGISTER_DATASET_NODES
        ):
            return False, "Last Node Not in Type Register Dataset Nodes"
        return (
            True,
            self.TYPE_REGISTER_DATASET_NODES[
                self.node_types[last_id_register_dataset_node]
            ],
        )

    def load_node(self, node_params):
        node_id = node_params["id"]
        node_type = node_params["type"]
        if node_type not in self.NODE_TYPES and node_type not in self.AI_NODES_TYPES:
            return True
        node_attributes = node_params["attributes"]
        node = self.NODE_TYPES[node_type]()
        if not node.load_properties(node_attributes, self.id2path):
            print("Load properties error:", node_attributes)
            return False
        if node_type in self.AI_NODES_TYPES:
            node.load_model()
        self.nodes[node_id] = node
        return True

    def load_connections(self):
        for node_params in self.workflow_data["nodes"]:
            node_id = node_params["id"]
            node_type = node_params["type"]
            self.node_types[node_id] = node_type
        for connection in self.workflow_data["connections"]:
            source_id = connection["sourceId"]
            target_id = connection["targetId"]
            output_index = connection["outputIndex"]
            input_index = connection["inputIndex"]
            if target_id not in self.input_connections:
                self.input_connections[target_id] = []
            self.input_connections[target_id].append(
                {input_index: (source_id, output_index)}
            )
            if source_id not in self.num_connections:
                self.num_connections[source_id] = 0
            if target_id not in self.num_connections:
                self.num_connections[target_id] = 0
            if (
                self.node_types[target_id] not in self.IGNORE_NODES_TYPES
                and self.node_types[target_id] not in self.REGISTER_DATASET_NODES_TYPES
            ):
                self.num_connections[source_id] += 1
            if self.node_types[target_id] in self.REGISTER_DATASET_NODES_TYPES:
                self.register_dataset_connections[source_id] = target_id

    def predict_node(
        self, id_current_node, output_nodes, image, id_input_node, offsets
    ):
        if id_current_node in output_nodes:
            return output_nodes[id_current_node]
        if id_current_node == id_input_node:
            offsets[id_current_node] = [None]
            result = {"image": image}
            output_nodes[id_current_node] = [result, True, "", {}]
            return output_nodes[id_current_node]
        node = self.nodes[id_current_node]
        params = {}
        cur_node_status = True
        cur_node_message = ""
        pre_node_offsets_id = None
        for connection in self.input_connections[id_current_node]:
            for input_idx, (source_id, output_idx) in connection.items():
                source_output, status, message, source_params = self.predict_node(
                    source_id, output_nodes, image, id_input_node, offsets
                )
                if not status:
                    cur_node_status = False
                    cur_node_message = message
                    break
                if source_id == id_input_node:
                    params[node.input_settings[input_idx]] = source_output["image"]
                    pre_node_offsets_id = source_id
                else:

                    params[node.input_settings[input_idx]] = source_output[
                        self.nodes[source_id].output_settings[output_idx]
                    ]
                    if node.input_settings[input_idx] == "image":
                        pre_node_offsets_id = source_id
        if not cur_node_status:
            return None, cur_node_status, cur_node_message, params
        if self.node_types[id_current_node] in self.IGNORE_NODES_TYPES:
            return None, True, "", params
        result, cur_node_offsets, status, message = node.process_image(params)
        output_nodes[id_current_node] = [result, status, message, params]
        if not status:
            return result, status, message, params

        if pre_node_offsets_id is not None:
            offsets[id_current_node] = offsets[pre_node_offsets_id].copy()
            offsets[id_current_node].append(cur_node_offsets)
        return result, cur_node_status, cur_node_message, params

    def map_to_original_point(self, current_point, offsets, original_image_size):
        x, y = current_point
        original_width, original_height = original_image_size[1], original_image_size[0]
        offset_sizes = []
        for offset in offsets:
            if offset is not None:
                if "ratio_width" in offset and offset["ratio_width"] != 1:
                    original_width, original_height = (
                        original_width * offset["ratio_width"],
                        original_height * offset["ratio_height"],
                    )
                elif (
                    "x" in offset
                    and "y" in offset
                    and "width" in offset
                    and "height" in offset
                ):
                    original_width = offset["width"]
                    original_height = offset["height"]
            offset_sizes.append((original_width, original_height))
        offset_sizes.reverse()

        for index, offset in enumerate(reversed(offsets)):
            sizes = offset_sizes[index]
            original_width, original_height = sizes
            if offset is None:
                continue
            if "flip" in offset and offset["flip"] is not None:
                if offset["flip"] == "horizontal":
                    x = original_width - x
                elif offset["flip"] == "vertical":
                    y = original_height - y
                elif offset["flip"] == "both":
                    x = original_width - x
                    y = original_height - y
            if "rotation" in offset and offset["rotation"] != 0:
                point_array = np.array([x, y, 1])
                center = (original_width // 2, original_height // 2)
                roi_matrix = cv2.getRotationMatrix2D(center, offset["rotation"], 1.0)
                roi_matrix_inv = cv2.invertAffineTransform(roi_matrix)
                point_array = roi_matrix_inv @ point_array
                x, y = point_array[0], point_array[1]

            if "ratio_width" in offset and offset["ratio_width"] != 1:
                x /= offset["ratio_width"]
                y /= offset["ratio_height"]

            if (
                "x" in offset
                and "y" in offset
                and "width" in offset
                and "height" in offset
            ):
                x += offset["x"]
                y += offset["y"]
        return int(round(x)), int(round(y))

    def predict_pipeline(self, image):
        output_nodes = {}
        offsets = {}
        id_input_node = self.input_nodes[0][0]
        id_output_node = self.id_output_nodes[0]
        output, status, message, params = self.predict_node(
            id_output_node, output_nodes, image.copy(), id_input_node, offsets
        )
        return output, status, message, params


if __name__ == "__main__":
    workflow_dir = "data/workflows/Test"
    workflow_processor = WorkflowProcessor(workflow_dir)
    workflow_processor.init_nodes()
    print(workflow_processor.nodes)
