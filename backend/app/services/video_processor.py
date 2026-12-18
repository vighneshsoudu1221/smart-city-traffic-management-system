import os
import cv2
import time
import threading
from datetime import datetime
from app.services.yolo_detector import YoloDetector
from app.services.tracker import VehicleTracker
from app.services.density_engine import DensityEngine
from app.services.alert_engine import AlertEngine
from app.models.traffic_record import TrafficRecord, CongestionLevel
from app.models.camera import Camera, CameraStatus
from app.models.detection_session import DetectionSession
from app.models.setting import SystemSetting
from app.database import db
from app.config import Config, PROJECT_ROOT, BACKEND_DIR

CONGESTION_RANK = {
    CongestionLevel.LOW: 0,
    CongestionLevel.MODERATE: 1,
    CongestionLevel.HIGH: 2,
    CongestionLevel.CRITICAL: 3,
}


class VideoProcessorThread(threading.Thread):
    def __init__(self, camera_id, source_type, source_url, capacity, socketio=None, app=None, camera_name=None):
        super().__init__()
        self.camera_id = camera_id
        self.camera_name = camera_name or f"Camera #{camera_id}"
        self.source_type = source_type
        self.source_url = source_url
        self.socketio = socketio
        self.app = app
        self.daemon = True
        self.is_running = False
        self.has_error = False

        settings = self._load_settings()
        self.capacity = capacity or settings["default_road_capacity"]
        self.target_fps = settings["processing_fps"]

        self.detector = YoloDetector(
            model_path=settings["yolo_model_path"],
            conf_threshold=settings["confidence_threshold"],
        )
        self.tracker = VehicleTracker()
        self.density_engine = DensityEngine(default_capacity=self.capacity)
        self.alert_engine = AlertEngine(persistence_seconds=settings["congestion_alert_hold_time"])

        self.latest_jpeg_bytes = None
        self.latest_telemetry = {}
        self.session_id = None
        self.last_db_save_time = 0
        self.peak_density = 0.0
        self.peak_congestion = CongestionLevel.LOW

    def _load_settings(self):
        defaults = {
            "confidence_threshold": Config.CONFIDENCE_THRESHOLD,
            "processing_fps": Config.PROCESSING_FPS,
            "default_road_capacity": Config.DEFAULT_ROAD_CAPACITY,
            "congestion_alert_hold_time": Config.CONGESTION_ALERT_HOLD_TIME,
            "yolo_model_path": Config.YOLO_MODEL_PATH,
        }
        if self.app:
            try:
                with self.app.app_context():
                    return SystemSetting.get_current().to_dict()
            except Exception:
                pass
        return defaults

    def apply_settings(self, settings):
        if "confidence_threshold" in settings:
            self.detector.update_confidence(settings["confidence_threshold"])
        if "processing_fps" in settings:
            self.target_fps = max(1, int(settings["processing_fps"]))
        if "congestion_alert_hold_time" in settings:
            self.alert_engine.persistence_seconds = max(1, int(settings["congestion_alert_hold_time"]))
        if "default_road_capacity" in settings:
            self.density_engine.default_capacity = max(1, int(settings["default_road_capacity"]))

    def stop(self):
        self.is_running = False

    def get_frame_jpeg(self):
        return self.latest_jpeg_bytes

    def _resolve_video_path(self, source_url):
        if source_url.startswith(("http://", "https://", "rtsp://", "rtmp://")):
            return source_url
        if os.path.isabs(source_url) or os.path.exists(source_url):
            return source_url
        for base in (PROJECT_ROOT, BACKEND_DIR, ".."):
            candidate = os.path.join(base, source_url)
            if os.path.exists(candidate):
                return candidate
        return source_url

    def run(self):
        self.is_running = True
        self.has_error = False
        print(f"[Video Processor] Starting worker thread for Camera #{self.camera_id} (Source: {self.source_url})...")

        cap = None
        try:
            if self.source_type == "WEBCAM":
                cam_index = int(self.source_url) if str(self.source_url).isdigit() else 0
                if os.name == "nt":
                    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
                else:
                    cap = cv2.VideoCapture(cam_index)
            else:
                video_path = self._resolve_video_path(str(self.source_url))
                cap = cv2.VideoCapture(video_path)
        except Exception as e:
            print(f"[Video Processor Error] Failed to open video source: {e}")
            self.has_error = True
            self._update_camera_status(CameraStatus.ERROR)
            self.is_running = False
            return

        if not cap or not cap.isOpened():
            print(f"[Video Processor Error] Camera source '{self.source_url}' is unavailable.")
            self.has_error = True
            self._update_camera_status(CameraStatus.ERROR)
            self.is_running = False
            return

        self._update_camera_status(CameraStatus.PROCESSING)
        self._start_detection_session()

        while self.is_running and cap.isOpened():
            frame_delay = 1.0 / float(max(1, self.target_fps))
            start_time = time.time()
            ret, frame = cap.read()

            if not ret:
                if self.source_type != "WEBCAM":
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = cap.read()
                    if not ret:
                        break
                else:
                    print(f"[Video Processor] Frame capture failed on Webcam #{self.camera_id}.")
                    break

            h, w = frame.shape[:2]
            if w > 1280:
                frame = cv2.resize(frame, (1280, int(h * (1280 / w))))

            # 1. Run YOLO object detection
            raw_detections = self.detector.detect(frame)

            # 2. Run vehicle tracking
            tracked_detections = self.tracker.update(raw_detections)

            # Count active vehicles in current frame by type
            active_counts = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0, "bicycle": 0}
            for det in tracked_detections:
                cls_name = det["class_name"]
                if cls_name in active_counts:
                    active_counts[cls_name] += 1

            active_total = len(tracked_detections)

            # 3. Calculate Traffic Density & Congestion Level
            density = self.density_engine.calculate_density(active_total, self.capacity)
            congestion_level = self.density_engine.classify_congestion(density)

            if density > self.peak_density:
                self.peak_density = density
            if CONGESTION_RANK.get(congestion_level, 0) > CONGESTION_RANK.get(self.peak_congestion, 0):
                self.peak_congestion = congestion_level

            # 4. Check for Alert Triggers
            self.alert_engine.check_and_generate_alert(
                self.camera_id, self.camera_name, density, congestion_level, self.socketio, self.app
            )

            # 5. Draw Annotations on Frame
            self._draw_annotations(frame, tracked_detections, active_total, density, congestion_level)

            # Encode frame to JPEG
            _, jpeg_buffer = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            self.latest_jpeg_bytes = jpeg_buffer.tobytes()

            # Construct Telemetry Payload
            telemetry = {
                "camera_id": self.camera_id,
                "camera_name": self.camera_name,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "vehicles": active_counts,
                "total": active_total,
                "cumulative_unique": self.tracker.total_unique_vehicles,
                "density": density,
                "congestion": congestion_level.value,
                "capacity": self.capacity,
                "source_type": self.source_type,
            }
            self.latest_telemetry = telemetry

            if self.socketio:
                self.socketio.emit("traffic_update", telemetry)

            # 6. Save periodic records to database (every 10 seconds)
            current_timestamp = time.time()
            if current_timestamp - self.last_db_save_time >= 10:
                self._save_traffic_record_to_db(active_total, active_counts, density, congestion_level)
                self.last_db_save_time = current_timestamp

            elapsed = time.time() - start_time
            sleep_time = max(0.001, frame_delay - elapsed)
            time.sleep(sleep_time)

        cap.release()
        self._end_detection_session()
        if not self.has_error:
            self._update_camera_status(CameraStatus.OFFLINE)
        self.is_running = False
        print(f"[Video Processor] Processing thread stopped for Camera #{self.camera_id}.")

    def _draw_annotations(self, frame, detections, active_total, density, congestion):
        """Draws bounding boxes, tracking IDs, vehicle labels, and HUD overlays on the OpenCV frame."""
        color_map = {
            "LOW": (0, 220, 0),
            "MODERATE": (0, 215, 255),
            "HIGH": (0, 140, 255),
            "CRITICAL": (0, 0, 255),
        }
        hud_color = color_map.get(congestion.value, (0, 220, 0))

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            cls_name = det["class_name"].upper()
            conf = int(det["confidence"] * 100)
            track_id = det.get("tracking_id", "?")

            label = f"#{track_id} {cls_name} {conf}%"

            cv2.rectangle(frame, (x1, y1), (x2, y2), hud_color, 2)
            (w, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, max(0, y1 - 20)), (x1 + w + 10, y1), hud_color, -1)
            cv2.putText(frame, label, (x1 + 5, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)

        cv2.rectangle(frame, (10, 10), (480, 95), (15, 15, 25), -1)
        cv2.rectangle(frame, (10, 10), (480, 95), hud_color, 2)

        hud_title = f"CAM #{self.camera_id} ({self.camera_name[:22]})"
        hud_metrics = f"Vehicles: {active_total} | Unique Total: {self.tracker.total_unique_vehicles}"
        hud_status = f"Density: {density}% | Congestion: {congestion.value}"

        cv2.putText(frame, hud_title, (20, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, hud_metrics, (20, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (220, 220, 220), 1, cv2.LINE_AA)
        cv2.putText(frame, hud_status, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.6, hud_color, 2, cv2.LINE_AA)

    def _save_traffic_record_to_db(self, total, counts, density, congestion):
        if self.app:
            with self.app.app_context():
                try:
                    record = TrafficRecord(
                        camera_id=self.camera_id,
                        timestamp=datetime.utcnow(),
                        total_vehicles=total,
                        cars=counts["car"],
                        motorcycles=counts["motorcycle"],
                        buses=counts["bus"],
                        trucks=counts["truck"],
                        bicycles=counts["bicycle"],
                        density=density,
                        congestion_level=congestion,
                    )
                    db.session.add(record)
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()
                    print(f"[DB Error] Failed to insert traffic record: {e}")

    def _update_camera_status(self, status):
        if self.app:
            with self.app.app_context():
                try:
                    cam = Camera.query.get(self.camera_id)
                    if cam:
                        cam.status = status
                        db.session.commit()
                        if self.socketio:
                            self.socketio.emit("camera_status", {"camera_id": self.camera_id, "status": status.value})
                except Exception as e:
                    db.session.rollback()
                    print(f"[DB Error] Failed to update camera status: {e}")

    def _start_detection_session(self):
        if self.app:
            with self.app.app_context():
                try:
                    session = DetectionSession(
                        camera_id=self.camera_id,
                        started_at=datetime.utcnow(),
                    )
                    db.session.add(session)
                    db.session.commit()
                    self.session_id = session.id
                except Exception as e:
                    db.session.rollback()

    def _end_detection_session(self):
        if self.app and self.session_id:
            with self.app.app_context():
                try:
                    session = DetectionSession.query.get(self.session_id)
                    if session:
                        session.ended_at = datetime.utcnow()
                        session.total_vehicles_tracked = self.tracker.total_unique_vehicles
                        session.peak_density = round(self.peak_density, 1)
                        session.peak_congestion = self.peak_congestion
                        db.session.commit()
                except Exception as e:
                    db.session.rollback()


class StreamManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(StreamManager, cls).__new__(cls)
            cls._instance.active_threads = {}
        return cls._instance

    def start_camera_stream(self, camera_id, source_type, source_url, capacity, socketio=None, app=None, camera_name=None):
        existing = self.active_threads.get(camera_id)
        if existing and existing.is_running:
            print(f"[Stream Manager] Stream for Camera #{camera_id} is already running.")
            return existing

        thread = VideoProcessorThread(
            camera_id, source_type, source_url, capacity, socketio, app, camera_name=camera_name
        )
        self.active_threads[camera_id] = thread
        thread.start()
        return thread

    def stop_camera_stream(self, camera_id):
        if camera_id in self.active_threads:
            thread = self.active_threads[camera_id]
            thread.stop()
            del self.active_threads[camera_id]
            print(f"[Stream Manager] Stopped stream for Camera #{camera_id}.")

    def is_stream_active(self, camera_id):
        thread = self.active_threads.get(camera_id)
        return bool(thread and (thread.is_running or thread.is_alive()))

    def apply_settings(self, settings):
        for thread in list(self.active_threads.values()):
            thread.apply_settings(settings)

    def get_stream_frame(self, camera_id):
        thread = self.active_threads.get(camera_id)
        if thread:
            return thread.get_frame_jpeg()
        return None

    def get_stream_telemetry(self, camera_id):
        thread = self.active_threads.get(camera_id)
        if thread:
            return thread.latest_telemetry
        return None


stream_manager = StreamManager()
