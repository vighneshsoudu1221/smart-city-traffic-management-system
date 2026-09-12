import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "smart-city-traffic-super-secret-key-2026")
    
    # MySQL Database Connection parameters
    DB_HOST = os.getenv("DATABASE_HOST", "localhost")
    DB_PORT = os.getenv("DATABASE_PORT", "3306")
    DB_NAME = os.getenv("DATABASE_NAME", "smart_traffic_db")
    DB_USER = os.getenv("DATABASE_USER", "root")
    DB_PASSWORD = os.getenv("DATABASE_PASSWORD", "root")
    USE_SQLITE_FALLBACK = os.getenv("USE_SQLITE_FALLBACK", "true").lower() in ("true", "1", "yes")

    # Construct MySQL SQLAlchemy URI
    MYSQL_SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    )
    SQLITE_SQLALCHEMY_DATABASE_URI = "sqlite:///smart_traffic.db"

    SQLALCHEMY_DATABASE_URI = MYSQL_SQLALCHEMY_DATABASE_URI
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Detection & AI settings
    YOLO_MODEL_PATH = os.getenv("YOLO_MODEL_PATH", "yolov8n.pt")
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.35))
    PROCESSING_FPS = int(os.getenv("PROCESSING_FPS", 15))
    DEFAULT_ROAD_CAPACITY = int(os.getenv("DEFAULT_ROAD_CAPACITY", 30))
    CONGESTION_ALERT_HOLD_TIME = int(os.getenv("CONGESTION_ALERT_HOLD_TIME", 10))
    
    # Server Config
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))

