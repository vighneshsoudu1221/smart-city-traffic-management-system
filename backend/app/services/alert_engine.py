import time
from datetime import datetime
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.traffic_record import CongestionLevel
from app.database import db

class AlertEngine:
    def __init__(self, persistence_seconds=10):
        self.persistence_seconds = persistence_seconds
        self.camera_high_density_start = {}  # camera_id -> timestamp when HIGH/CRITICAL started
        self.active_alert_ids = {}            # camera_id -> alert_db_id

    def check_and_generate_alert(self, camera_id, camera_name, density, congestion_level, socketio=None, app=None):
        """
        Evaluates density and congestion levels. If HIGH or CRITICAL persists for > persistence_seconds,
        generates and stores an Alert in MySQL and pushes it live over WebSockets.
        """
        current_time = time.time()

        if congestion_level in (CongestionLevel.HIGH, CongestionLevel.CRITICAL):
            if camera_id not in self.camera_high_density_start:
                self.camera_high_density_start[camera_id] = current_time
            else:
                elapsed = current_time - self.camera_high_density_start[camera_id]
                if elapsed >= self.persistence_seconds and camera_id not in self.active_alert_ids:
                    # Create DB alert record
                    severity = AlertSeverity.CRITICAL if congestion_level == CongestionLevel.CRITICAL else AlertSeverity.HIGH
                    alert_type = f"{congestion_level.value}_TRAFFIC_CONGESTION"
                    msg = f"Heavy congestion persistent for {int(elapsed)}s at {camera_name} (Density: {density}%)."

                    if app:
                        with app.app_context():
                            new_alert = Alert(
                                camera_id=camera_id,
                                alert_type=alert_type,
                                severity=severity,
                                message=msg,
                                status=AlertStatus.ACTIVE,
                                timestamp=datetime.utcnow()
                            )
                            db.session.add(new_alert)
                            db.session.commit()
                            alert_dict = new_alert.to_dict()
                            self.active_alert_ids[camera_id] = new_alert.id

                            if socketio:
                                socketio.emit("alert_created", alert_dict)
                                print(f"[Alert Engine] Triggered live alert: {msg}")
        else:
            # Reset high density start time if traffic subsides
            if camera_id in self.camera_high_density_start:
                del self.camera_high_density_start[camera_id]
            if camera_id in self.active_alert_ids:
                del self.active_alert_ids[camera_id]
