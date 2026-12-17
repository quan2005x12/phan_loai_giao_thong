from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BASE_DIR / "artifacts"
UPLOADS_DIR = BASE_DIR / "data" / "uploads"
DB_PATH = BASE_DIR / "data" / "traffic_history.db"

SEED = 42

KAGGLE_DATASET_SLUG = "yash88600/miotcd-dataset-50000-imagesclassification"

TARGET_CLASSES = [
    "car",
    "motorcycle",
    "bicycle",
    "bus",
    "single_unit_truck",
]

CLASS_LABELS_VI = {
    "car": "Ô tô con",
    "motorcycle": "Xe máy",
    "bicycle": "Xe đạp",
    "bus": "Xe buýt",
    "single_unit_truck": "Xe tải",
    "Khong_Ro": "Không rõ / Quá mờ",
}

CLASS_COLORS = {
    "car": "#38bdf8",
    "motorcycle": "#f59e0b",
    "bicycle": "#10b981",
    "bus": "#a855f7",
    "single_unit_truck": "#ef4444",
    "Khong_Ro": "#94a3b8",
}

# Preprocessing thresholds (matching Untitled6.ipynb)
MIN_IMAGE_SIZE = 64
BLUR_DROP_RATIO = 0.15
VALID_IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp")

# CLIP configuration
CLIP_MODEL_ID = "openai/clip-vit-base-patch32"

TYPE_PROMPTS = {
    "Oto": "a photo of a passenger car, sedan, hatchback, or SUV",
    "XeMay": "a photo of a motorcycle, motorbike, or motor scooter",
    "XeDap": "a photo of a bicycle with pedals",
    "XeBuyt": "a photo of a large public transit bus or coach with many windows",
    "XeTai": "a photo of a cargo truck, box truck, or lorry",
}

STRUCT_PROMPTS = {
    "CauTruc_2Banh": "a small two-wheeled vehicle",
    "CauTruc_4BanhNho": "a medium four-wheeled passenger car",
    "CauTruc_XeLon": "a large heavy commercial vehicle like a bus or truck",
}

TYPE_KEYS = list(TYPE_PROMPTS.keys())
STRUCT_KEYS = list(STRUCT_PROMPTS.keys())
FEATURE_COLUMNS = TYPE_KEYS + STRUCT_KEYS

# Apriori CARs defaults
DEFAULT_MIN_SUPPORT = 0.02
DEFAULT_MIN_CONFIDENCE = 0.50
DEFAULT_MIN_LIFT = 1.50

# Grid search space (matching Cell 8)
GRID_SUPPORT_LIST = [0.01, 0.02, 0.05]
GRID_CONFIDENCE_LIST = [0.40, 0.50, 0.60, 0.70, 0.80, 0.90]

# YOLOv8s detector defaults (matching Cell 7)
YOLO_MODEL_NAME = "yolov8s.pt"
VEHICLE_COCO_IDS = [1, 2, 3, 5, 7]  # bicycle, car, motorcycle, bus, truck
DEFAULT_MIN_CLIP_CONF = 0.45
