import cv2
class PreprocessTool:
    def __init__(self):
        pass

    def load_properties(self, attributes, id2path):
        self.id2path = id2path
        for prop_path, prop_types in self.properties.items():
            if prop_path not in attributes:
                print(f"Error setting attribute {prop_path} not in attributes")
                return False
            for attr_name, attr_type in prop_types.items():
                value = attributes.get(prop_path)
                try:
                    setattr(self, attr_name, attr_type(value))
                except (ValueError, TypeError):
                    print(f"Error setting attribute {attr_name} to {attr_type} ")
                    return False
        return True

    def process_image(self, params):
        pass

    def convert_color(self, image, color_space="all"):
        if len(image.shape) < 3:
            channels = 1
        else:
            channels = image.shape[2]

        if color_space == "all":
            return image
        if color_space == "gray" and channels == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        elif color_space == "bgr" and channels == 1:
            return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        return image

    def predict_image(self, image):
        pass

    def close(self):
        pass
