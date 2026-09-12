from datetime import datetime
from app.database import db
from app.models.traffic_record import CongestionLevel

class DetectionSession(db.Model):
    __tablename__ = "detection_sessions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, db.ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime, nullable=True)
    total_vehicles_tracked = db.Column(db.Integer, default=0)
    peak_density = db.Column(db.Float, default=0.0)
    peak_congestion = db.Column(db.Enum(CongestionLevel), default=CongestionLevel.LOW)

    def to_dict(self):
        return {
            "id": self.id,
            "camera_id": self.camera_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "total_vehicles_tracked": self.total_vehicles_tracked,
            "peak_density": round(self.peak_density, 1),
            "peak_congestion": self.peak_congestion.value if isinstance(self.peak_congestion, CongestionLevel) else str(self.peak_congestion)
        }
