from flask import Blueprint, request, jsonify
from app.models.setting import SystemSetting
from app.services.video_processor import stream_manager
from app.database import db
from app.utils.auth import token_required, roles_required

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@settings_bp.route("", methods=["GET"])
@token_required
def get_settings():
    setting = SystemSetting.get_current()
    return jsonify({"settings": setting.to_dict()}), 200


@settings_bp.route("", methods=["PUT"])
@roles_required("ADMIN", "OPERATOR")
def update_settings():
    data = request.get_json() or {}
    setting = SystemSetting.get_current()

    try:
        if "confidence_threshold" in data:
            conf = float(data["confidence_threshold"])
            if not (0.1 <= conf <= 0.95):
                return jsonify({"error": "Confidence threshold must be between 0.10 and 0.95"}), 400
            setting.confidence_threshold = round(conf, 2)

        if "processing_fps" in data:
            fps = int(data["processing_fps"])
            if not (1 <= fps <= 60):
                return jsonify({"error": "Processing FPS must be between 1 and 60"}), 400
            setting.processing_fps = fps

        if "default_road_capacity" in data:
            cap = int(data["default_road_capacity"])
            if cap < 1:
                return jsonify({"error": "Default road capacity must be at least 1"}), 400
            setting.default_road_capacity = cap

        if "congestion_alert_hold_time" in data:
            hold = int(data["congestion_alert_hold_time"])
            if hold < 1:
                return jsonify({"error": "Congestion alert persistence must be at least 1 second"}), 400
            setting.congestion_alert_hold_time = hold
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric value in settings"}), 400

    db.session.commit()

    payload = setting.to_dict()
    stream_manager.apply_settings(payload)

    return jsonify({"message": "Settings updated successfully", "settings": payload}), 200
