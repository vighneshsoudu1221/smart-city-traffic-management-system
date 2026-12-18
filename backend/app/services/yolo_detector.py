import os
import torch
import numpy as np
from ultralytics import YOLO
from app.config import Config, BACKEND_DIR

# COCO Vehicle class IDs mapping
VEHICLE_CLASS_MAP = {
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}

class YoloDetector:
    def __init__(self, model_path=None, conf_threshold=None):
        self.model_path = model_path or Config.YOLO_MODEL_PATH
        self.conf_threshold = conf_threshold if conf_threshold is not None else Config.CONFIDENCE_THRESHOLD
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            model_path = self.model_path
            if not os.path.isabs(model_path) and not os.path.exists(model_path):
                candidate = os.path.join(BACKEND_DIR, model_path)
                if os.path.exists(candidate):
                    model_path = candidate
            print(f"[YOLO] Loading model from '{model_path}'...")
            self.model = YOLO(model_path)
            print("[YOLO] Model loaded successfully.")
        except Exception as e:
            print(f"[YOLO Error] Failed to load YOLO model: {e}")
            self.model = None

    def update_confidence(self, new_conf):
        self.conf_threshold = float(new_conf)

    def detect(self, frame):
        """
        Runs object detection on input OpenCV frame (BGR image).
        Filters only vehicle classes (car, motorcycle, bus, truck, bicycle).
        Returns list of detection dictionaries.
        """
        if self.model is None or frame is None:
            return []

        results = self.model(frame, verbose=False, conf=self.conf_threshold)[0]
        detections = []

        if results.boxes is not None:
            for box in results.boxes:
                cls_id = int(box.cls[0].item())
                if cls_id in VEHICLE_CLASS_MAP:
                    conf = float(box.conf[0].item())
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    detections.append({
                        "class_id": cls_id,
                        "class_name": VEHICLE_CLASS_MAP[cls_id],
                        "confidence": round(conf, 3),
                        "bbox": [int(x1), int(y1), int(x2), int(y2)]
                    })

        return detections
