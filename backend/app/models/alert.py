import enum
from datetime import datetime
from app.database import db

class AlertSeverity(str, enum.Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class AlertStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"

class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, db.ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.Enum(AlertSeverity), default=AlertSeverity.HIGH, nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(AlertStatus), default=AlertStatus.ACTIVE, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    resolved_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        camera_name = self.camera.name if self.camera else f"Camera #{self.camera_id}"
        camera_location = self.camera.location if self.camera else "Unknown"
        return {
            "id": self.id,
            "camera_id": self.camera_id,
            "camera_name": camera_name,
            "location": camera_location,
            "alert_type": self.alert_type,
            "severity": self.severity.value if isinstance(self.severity, AlertSeverity) else str(self.severity),
            "message": self.message,
            "status": self.status.value if isinstance(self.status, AlertStatus) else str(self.status),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None
        }
