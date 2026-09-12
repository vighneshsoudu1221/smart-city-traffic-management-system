import enum
from datetime import datetime
from app.database import db

class SourceType(str, enum.Enum):
    WEBCAM = "WEBCAM"
    VIDEO_FILE = "VIDEO_FILE"
    RTSP = "RTSP"
    HTTP = "HTTP"

class CameraStatus(str, enum.Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    PROCESSING = "PROCESSING"
    ERROR = "ERROR"

class Camera(db.Model):
    __tablename__ = "cameras"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    source_type = db.Column(db.Enum(SourceType), default=SourceType.WEBCAM, nullable=False)
    source_url = db.Column(db.String(500), default="0")
    latitude = db.Column(db.Float, default=40.7128)
    longitude = db.Column(db.Float, default=-74.0060)
    capacity = db.Column(db.Integer, default=35)
    status = db.Column(db.Enum(CameraStatus), default=CameraStatus.OFFLINE, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    traffic_records = db.relationship("TrafficRecord", backref="camera", cascade="all, delete-orphan")
    alerts = db.relationship("Alert", backref="camera", cascade="all, delete-orphan")
    sessions = db.relationship("DetectionSession", backref="camera", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "source_type": self.source_type.value if isinstance(self.source_type, SourceType) else str(self.source_type),
            "source_url": self.source_url,
            "latitude": float(self.latitude) if self.latitude else 40.7128,
            "longitude": float(self.longitude) if self.longitude else -74.0060,
            "capacity": self.capacity,
            "status": self.status.value if isinstance(self.status, CameraStatus) else str(self.status),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
