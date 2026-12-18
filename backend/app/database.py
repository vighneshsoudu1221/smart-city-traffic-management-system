import time
import pymysql
from flask_sqlalchemy import SQLAlchemy
from app.config import Config

db = SQLAlchemy()


def init_db(app):
    """
    Initializes SQLAlchemy DB with optional retry for containerized MySQL startup
    and SQLite fallback if enabled.
    """
    mysql_uri = Config.MYSQL_SQLALCHEMY_DATABASE_URI
    sqlite_uri = Config.SQLITE_SQLALCHEMY_DATABASE_URI

    retries = max(1, Config.DB_CONNECT_RETRIES)
    connected = False
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            connection = pymysql.connect(
                host=Config.DB_HOST,
                port=int(Config.DB_PORT),
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                connect_timeout=Config.DB_CONNECT_TIMEOUT,
                autocommit=True,
            )
            with connection.cursor() as cursor:
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                )
            connection.close()
            app.config["SQLALCHEMY_DATABASE_URI"] = mysql_uri
            connected = True
            print(f"[Database] Connected to MySQL and verified database '{Config.DB_NAME}'.")
            break
        except Exception as e:
            last_error = e
            print(f"[Database Warning] Attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                time.sleep(2)

    if not connected:
        if Config.USE_SQLITE_FALLBACK:
            print("[Database] Switching to local SQLite database fallback for reliability.")
            app.config["SQLALCHEMY_DATABASE_URI"] = sqlite_uri
        else:
            raise last_error

    db.init_app(app)

    with app.app_context():
        # Import models so tables are registered
        from app.models import user, camera, traffic_record, alert, detection_session, setting  # noqa: F401
        db.create_all()
        seed_initial_data()
        _reset_stale_camera_statuses()


def _reset_stale_camera_statuses():
    """Reset any cameras left in PROCESSING state after an unclean shutdown."""
    from app.models.camera import Camera, CameraStatus

    stale = Camera.query.filter(Camera.status == CameraStatus.PROCESSING).all()
    if stale:
        for cam in stale:
            cam.status = CameraStatus.OFFLINE
        db.session.commit()

def seed_initial_data():
    """Seed initial admin/operator users, default cameras, and sample historical records if tables are empty."""
    from app.models.user import User, UserRole
    from app.models.camera import Camera, CameraStatus, SourceType
    from app.models.traffic_record import TrafficRecord, CongestionLevel
    from app.models.alert import Alert, AlertSeverity, AlertStatus
    from werkzeug.security import generate_password_hash
    from datetime import datetime, timedelta

    # 1. Seed Users
    if User.query.count() == 0:
        admin_user = User(
            name="Traffic Administrator",
            email="admin@smartcity.gov",
            password_hash=generate_password_hash("admin123"),
            role=UserRole.ADMIN
        )
        operator_user = User(
            name="Control Operator",
            email="operator@smartcity.gov",
            password_hash=generate_password_hash("operator123"),
            role=UserRole.OPERATOR
        )
        viewer_user = User(
            name="Public Viewer",
            email="viewer@smartcity.gov",
            password_hash=generate_password_hash("viewer123"),
            role=UserRole.VIEWER
        )
        db.session.add_all([admin_user, operator_user, viewer_user])
        db.session.commit()
        print("[Database Seed] Seeded default users (admin@smartcity.gov / admin123).")

    # 2. Seed Cameras
    if Camera.query.count() == 0:
        cam1 = Camera(
            id=1,
            name="Webcam Feed (Live)",
            location="Downtown Junction Cam 01",
            source_type=SourceType.WEBCAM,
            source_url="0",
            latitude=40.712776,
            longitude=-74.005974,
            capacity=30,
            status=CameraStatus.OFFLINE
        )
        cam2 = Camera(
            id=2,
            name="Demo Traffic Video",
            location="Central Avenue Expressway",
            source_type=SourceType.VIDEO_FILE,
            source_url="videos/sample_traffic.mp4",
            latitude=40.758896,
            longitude=-73.985130,
            capacity=40,
            status=CameraStatus.OFFLINE
        )
        cam3 = Camera(
            id=3,
            name="North Plaza Interchange",
            location="North Highway Overpass",
            source_type=SourceType.VIDEO_FILE,
            source_url="videos/sample_traffic.mp4",
            latitude=40.730610,
            longitude=-73.935242,
            capacity=50,
            status=CameraStatus.OFFLINE
        )
        db.session.add_all([cam1, cam2, cam3])
        db.session.commit()
        print("[Database Seed] Seeded initial camera records.")

    # 3. Seed Sample Traffic Records if empty
    if TrafficRecord.query.count() == 0:
        now = datetime.now()
        sample_records = [
            TrafficRecord(camera_id=1, timestamp=now - timedelta(hours=5), total_vehicles=12, cars=8, motorcycles=2, buses=1, trucks=1, bicycles=0, density=40.0, congestion_level=CongestionLevel.MODERATE),
            TrafficRecord(camera_id=1, timestamp=now - timedelta(hours=4), total_vehicles=22, cars=14, motorcycles=4, buses=2, trucks=2, bicycles=0, density=73.3, congestion_level=CongestionLevel.HIGH),
            TrafficRecord(camera_id=1, timestamp=now - timedelta(hours=3), total_vehicles=29, cars=18, motorcycles=5, buses=3, trucks=3, bicycles=0, density=96.6, congestion_level=CongestionLevel.CRITICAL),
            TrafficRecord(camera_id=1, timestamp=now - timedelta(hours=2), total_vehicles=18, cars=12, motorcycles=3, buses=1, trucks=2, bicycles=0, density=60.0, congestion_level=CongestionLevel.MODERATE),
            TrafficRecord(camera_id=1, timestamp=now - timedelta(hours=1), total_vehicles=10, cars=7, motorcycles=2, buses=1, trucks=0, bicycles=0, density=33.3, congestion_level=CongestionLevel.MODERATE),
            TrafficRecord(camera_id=2, timestamp=now - timedelta(hours=5), total_vehicles=15, cars=10, motorcycles=3, buses=1, trucks=1, bicycles=0, density=37.5, congestion_level=CongestionLevel.MODERATE),
            TrafficRecord(camera_id=2, timestamp=now - timedelta(hours=4), total_vehicles=32, cars=20, motorcycles=6, buses=4, trucks=2, bicycles=0, density=80.0, congestion_level=CongestionLevel.HIGH),
            TrafficRecord(camera_id=2, timestamp=now - timedelta(hours=3), total_vehicles=38, cars=24, motorcycles=7, buses=4, trucks=3, bicycles=0, density=95.0, congestion_level=CongestionLevel.CRITICAL),
        ]
        db.session.add_all(sample_records)

        alert1 = Alert(
            camera_id=1,
            alert_type="CRITICAL_CONGESTION",
            severity=AlertSeverity.CRITICAL,
            message="Heavy congestion detected at Downtown Junction Cam 01 (Density: 96.6%).",
            status=AlertStatus.RESOLVED,
            timestamp=now - timedelta(hours=3)
        )
        alert2 = Alert(
            camera_id=2,
            alert_type="HIGH_TRAFFIC_DENSITY",
            severity=AlertSeverity.HIGH,
            message="High vehicle density detected at Central Avenue Expressway (Density: 80.0%).",
            status=AlertStatus.ACTIVE,
            timestamp=now - timedelta(hours=3)
        )
        db.session.add_all([alert1, alert2])
        db.session.commit()
        print("[Database Seed] Seeded historical traffic analytics and sample alerts.")

    # 4. Seed System Settings if empty
    from app.models.setting import SystemSetting
    SystemSetting.get_current()
