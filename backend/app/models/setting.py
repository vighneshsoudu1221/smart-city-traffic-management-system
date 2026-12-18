from datetime import datetime
from app.database import db
from app.config import Config


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    confidence_threshold = db.Column(db.Float, default=Config.CONFIDENCE_THRESHOLD, nullable=False)
    processing_fps = db.Column(db.Integer, default=Config.PROCESSING_FPS, nullable=False)
    default_road_capacity = db.Column(db.Integer, default=Config.DEFAULT_ROAD_CAPACITY, nullable=False)
    congestion_alert_hold_time = db.Column(db.Integer, default=Config.CONGESTION_ALERT_HOLD_TIME, nullable=False)
    yolo_model_path = db.Column(db.String(255), default=Config.YOLO_MODEL_PATH, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @classmethod
    def get_current(cls):
        setting = cls.query.get(1)
        if not setting:
            setting = cls(
                id=1,
                confidence_threshold=Config.CONFIDENCE_THRESHOLD,
                processing_fps=Config.PROCESSING_FPS,
                default_road_capacity=Config.DEFAULT_ROAD_CAPACITY,
                congestion_alert_hold_time=Config.CONGESTION_ALERT_HOLD_TIME,
                yolo_model_path=Config.YOLO_MODEL_PATH,
            )
            db.session.add(setting)
            db.session.commit()
        return setting

    def to_dict(self):
        return {
            "confidence_threshold": round(float(self.confidence_threshold), 2),
            "processing_fps": int(self.processing_fps),
            "default_road_capacity": int(self.default_road_capacity),
            "congestion_alert_hold_time": int(self.congestion_alert_hold_time),
            "yolo_model_path": self.yolo_model_path,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
