import enum
from datetime import datetime
from app.database import db

class CongestionLevel(str, enum.Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class TrafficRecord(db.Model):
    __tablename__ = "traffic_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    camera_id = db.Column(db.Integer, db.ForeignKey("cameras.id", ondelete="CASCADE"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    total_vehicles = db.Column(db.Integer, default=0, nullable=False)
    cars = db.Column(db.Integer, default=0, nullable=False)
    motorcycles = db.Column(db.Integer, default=0, nullable=False)
    buses = db.Column(db.Integer, default=0, nullable=False)
    trucks = db.Column(db.Integer, default=0, nullable=False)
    bicycles = db.Column(db.Integer, default=0, nullable=False)
    density = db.Column(db.Float, default=0.0, nullable=False)
    congestion_level = db.Column(db.Enum(CongestionLevel), default=CongestionLevel.LOW, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "camera_id": self.camera_id,
            "camera_name": self.camera.name if self.camera else f"Cam #{self.camera_id}",
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "total_vehicles": self.total_vehicles,
            "vehicles": {
                "car": self.cars,
                "motorcycle": self.motorcycles,
                "bus": self.buses,
                "truck": self.trucks,
                "bicycle": self.bicycles
            },
            "cars": self.cars,
            "motorcycles": self.motorcycles,
            "buses": self.buses,
            "trucks": self.trucks,
            "bicycles": self.bicycles,
            "density": round(self.density, 1),
            "congestion_level": self.congestion_level.value if isinstance(self.congestion_level, CongestionLevel) else str(self.congestion_level)
        }
