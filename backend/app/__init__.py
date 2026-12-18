from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO
from app.config import Config
from app.database import init_db

socketio = SocketIO(cors_allowed_origins=Config.CORS_ORIGINS)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Enable CORS
    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

    # Initialize Database
    init_db(app)

    # Initialize SocketIO
    socketio.init_app(app, cors_allowed_origins=Config.CORS_ORIGINS)
    from app.websocket.socket_events import register_socket_events
    register_socket_events(socketio)

    # Register Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.camera_routes import camera_bp
    from app.routes.traffic_routes import traffic_bp
    from app.routes.alert_routes import alert_bp
    from app.routes.analytics_routes import analytics_bp
    from app.routes.settings_routes import settings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(camera_bp)
    app.register_blueprint(traffic_bp)
    app.register_blueprint(alert_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(settings_bp)

    @app.route("/api/health")
    def health_check():
        return {"status": "ok", "message": "Smart City Traffic Monitoring API is running."}, 200

    return app
