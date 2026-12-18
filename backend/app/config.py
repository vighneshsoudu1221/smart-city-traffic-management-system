import os
from dotenv import load_dotenv

load_dotenv()

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROJECT_ROOT = os.path.abspath(os.path.join(BACKEND_DIR, ".."))

# Ensure Ultralytics stores its settings in a writable directory inside instance/
_yolo_cfg_dir = os.path.join(BACKEND_DIR, "instance", "ultralytics")
os.makedirs(_yolo_cfg_dir, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", _yolo_cfg_dir)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "smart-city-traffic-super-secret-key-2026")

    # MySQL Database Connection parameters
    DB_HOST = os.getenv("DATABASE_HOST", "localhost")
    DB_PORT = os.getenv("DATABASE_PORT", "3306")
    DB_NAME = os.getenv("DATABASE_NAME", "smart_traffic_db")
    DB_USER = os.getenv("DATABASE_USER", "root")
    DB_PASSWORD = os.getenv("DATABASE_PASSWORD", "root")
    DB_CONNECT_TIMEOUT = int(os.getenv("DB_CONNECT_TIMEOUT", 3))
    DB_CONNECT_RETRIES = int(os.getenv("DB_CONNECT_RETRIES", 1))
    USE_SQLITE_FALLBACK = os.getenv("USE_SQLITE_FALLBACK", "true").lower() in ("true", "1", "yes")

    # Construct MySQL SQLAlchemy URI (or use explicit DATABASE_URL if provided)
    MYSQL_SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4",
    )
    SQLITE_SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BACKEND_DIR, 'instance', 'smart_traffic.db')}"

    SQLALCHEMY_DATABASE_URI = MYSQL_SQLALCHEMY_DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Detection & AI settings
    YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", os.path.join(BACKEND_DIR, "yolov8n.pt"))
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.35))
    PROCESSING_FPS = int(os.getenv("PROCESSING_FPS", 15))
    DEFAULT_ROAD_CAPACITY = int(os.getenv("DEFAULT_ROAD_CAPACITY", 30))
    CONGESTION_ALERT_HOLD_TIME = int(os.getenv("CONGESTION_ALERT_HOLD_TIME", 10))

    # Server & CORS Config
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
