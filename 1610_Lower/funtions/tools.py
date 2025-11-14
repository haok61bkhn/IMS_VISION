import yaml
import os
from .plc import PLC
from .camera import Camera
import math
import cv2
import numpy as np
import serial.tools.list_ports

DATA_DIR = "DATA"
DATA_FILE = "config/config.yaml"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

CANDY_LOW_THRESHOLD = 27
CANDY_HIGH_THRESHOLD = 100
GAUSSIAN_KERNEL_SIZE = 1


def extract_edges(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (GAUSSIAN_KERNEL_SIZE, GAUSSIAN_KERNEL_SIZE), 0)  # Reduce noise
    edges = cv2.Canny(blurred, CANDY_LOW_THRESHOLD, CANDY_HIGH_THRESHOLD)  # Adaptive thresholds
    return edges


def find_template(image, template, threshold=0.5):
    image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    edges_image = cv2.Canny(image, CANDY_LOW_THRESHOLD, CANDY_HIGH_THRESHOLD)
    edges_template = cv2.Canny(template, CANDY_LOW_THRESHOLD, CANDY_HIGH_THRESHOLD)
    result = cv2.matchTemplate(edges_image, edges_template, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

    matches = []
    if max_val >= threshold:
        matches.append(
            (
                max_loc[0],
                max_loc[1],
                max_loc[0] + template.shape[1],
                max_loc[1] + template.shape[0],
            )
        )

    return matches


def compute_ssim(img1, img2):
    mean1, mean2 = np.mean(img1), np.mean(img2)
    var1, var2 = np.var(img1), np.var(img2)
    covar = np.mean((img1 - mean1) * (img2 - mean2))
    C1, C2 = 0.01**2, 0.03**2
    ssim = ((2 * mean1 * mean2 + C1) * (2 * covar + C2)) / (
        (mean1**2 + mean2**2 + C1) * (var1 + var2 + C2)
    )
    return ssim


def orb_feature_match(img1, img2):
    orb = cv2.ORB_create()
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)
    if des1 is None or des2 is None:
        return 0.0
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)
    if len(matches) == 0:
        return 0.0
    match_score = len(matches) / max(len(kp1), len(kp2))
    return match_score


def compare_images(img1, template_img, threshold, weight_ssim=0.6, weight_orb=0.4):
    if img1.shape != template_img.shape:
        img1 = cv2.resize(img1, (template_img.shape[1], template_img.shape[0]))
    edges1 = extract_edges(img1)
    edges2 = extract_edges(template_img)
    edge_similarity = compute_ssim(edges1, edges2)
    feature_similarity = orb_feature_match(img1, template_img)
    final_similarity = (weight_ssim * edge_similarity) + (
        weight_orb * feature_similarity
    )

    return final_similarity > threshold, final_similarity, edges1


def get_point(bt_x, bt_y):
    try:
        x = float(bt_x.text())
        y = float(bt_y.text())
        x = int(x)
        y = int(y)
        return x, y
    except:
        return None, None


def draw_object(center_x, center_y, width, height, angle, frame, color=(0, 0, 255)):
    box = cv2.boxPoints(((center_x, center_y), (width, height), angle))
    box = np.int0(box)
    cv2.drawContours(frame, [box], 0, color, 2)


def draw_region(frame, x_center, y_center, region_w, region_h):
    x1 = int(x_center - region_w / 2)
    y1 = int(y_center - region_h / 2)
    x2 = int(x_center + region_w / 2)
    y2 = int(y_center + region_h / 2)
    cv2.rectangle(
        frame,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        2,
    )


def draw_rotated_object(image, x, y, angle, width, height):
    angle_rad = math.radians(angle)
    cos_val = math.cos(angle_rad)
    sin_val = math.sin(angle_rad)
    x0 = int(x - width / 2 * cos_val - height / 2 * sin_val)
    y0 = int(y - width / 2 * sin_val + height / 2 * cos_val)
    x1 = int(x + width / 2 * cos_val - height / 2 * sin_val)
    y1 = int(y + width / 2 * sin_val + height / 2 * cos_val)
    x2 = int(2 * x - x0)
    y2 = int(2 * y - y0)
    x3 = int(2 * x - x1)
    y3 = int(2 * y - y1)

    cv2.line(image, (x0, y0), (x1, y1), (0, 255, 0), 1)
    cv2.line(image, (x1, y1), (x2, y2), (0, 255, 0), 1)
    cv2.line(image, (x2, y2), (x3, y3), (0, 255, 0), 1)
    cv2.line(image, (x3, y3), (x0, y0), (0, 255, 0), 1)


def login(username, password):
    if username == "admin" and password == "admin":
        return True, True
    if username == "" and password == "":
        return True, False
    return False, False


def get_all_keys(dictionary):
    try:
        keys = []
        for key, value in dictionary.items():
            keys.append(key)
            if isinstance(value, dict):
                keys.extend(get_all_keys(value))
        return keys
    except:
        return []


def get_old_data():
    if os.path.exists(DATA_FILE):
        configs = yaml.load(open(DATA_FILE, "r"), Loader=yaml.FullLoader)
        is_full = len(get_all_keys(configs)) == 34
        if configs is None:
            configs = {}
        return configs, is_full
    else:
        return {}, False


def save_config(config):
    temp_file = DATA_FILE + ".tmp"
    with open(temp_file, "w") as f:
        yaml.dump(config, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp_file, DATA_FILE)
    try:
        os.sync()
    except:
        pass

def check_connect_plc(port, baudrate, timeout):
    try:
        print(str(port), int(baudrate), float(timeout))
        return PLC(str(port), int(baudrate), float(timeout))
    except Exception as e:
        print(e)
        return None
    



def get_main_plc_port():
    by_id_path = "/dev/serial/by-id"
    if not os.path.exists(by_id_path):
        return None

    ports_map = {}
    for dev in os.listdir(by_id_path):
        full_path = os.path.join(by_id_path, dev)
        real_dev = os.path.realpath(full_path)
        ports_map[dev] = real_dev

    for name, tty in ports_map.items():
        # if "-if00" in name and "_D" not in name:
            for p in serial.tools.list_ports.comports():
                if p.device == tty:
                    return p.device
    return None

def get_available_com_ports():
    ports = get_main_plc_port()
    if ports is None:
        return {"None": "None"}
    else:
        return {"None": "None", "PLC": ports}