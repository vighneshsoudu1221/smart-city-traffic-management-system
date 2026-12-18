import time
from flask import Blueprint, request, jsonify, Response, current_app
from app.models.camera import Camera, CameraStatus, SourceType
from app.services.video_processor import stream_manager
from app.database import db
from app.utils.auth import token_required, roles_required

camera_bp = Blueprint("camera", __name__, url_prefix="/api/cameras")


@camera_bp.route("", methods=["GET"])
@token_required
def get_cameras():
    cameras = Camera.query.all()
    return jsonify({"cameras": [c.to_dict() for c in cameras]}), 200


@camera_bp.route("/<int:camera_id>", methods=["GET"])
@token_required
def get_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404
    return jsonify({"camera": camera.to_dict()}), 200


@camera_bp.route("", methods=["POST"])
@roles_required("ADMIN")
def create_camera():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    location = (data.get("location") or "").strip()
    source_type_str = str(data.get("source_type", "WEBCAM")).upper()
    source_url = str(data.get("source_url", "0")).strip()

    if not name or not location:
        return jsonify({"error": "Camera name and location are required"}), 400

    try:
        latitude = float(data.get("latitude", 40.7128))
        longitude = float(data.get("longitude", -74.0060))
        capacity = max(1, int(data.get("capacity", 35)))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric values for latitude, longitude, or capacity"}), 400

    try:
        source_type = SourceType[source_type_str]
    except KeyError:
        return jsonify({"error": f"Invalid source_type '{source_type_str}'"}), 400

    camera = Camera(
        name=name,
        location=location,
        source_type=source_type,
        source_url=source_url,
        latitude=latitude,
        longitude=longitude,
        capacity=capacity,
        status=CameraStatus.OFFLINE,
    )
    db.session.add(camera)
    db.session.commit()

    return jsonify({"message": "Camera created successfully", "camera": camera.to_dict()}), 201


@camera_bp.route("/<int:camera_id>", methods=["PUT"])
@roles_required("ADMIN")
def update_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    data = request.get_json() or {}
    camera.name = (data.get("name", camera.name) or "").strip() or camera.name
    camera.location = (data.get("location", camera.location) or "").strip() or camera.location

    if "source_type" in data:
        try:
            camera.source_type = SourceType[str(data["source_type"]).upper()]
        except KeyError:
            return jsonify({"error": f"Invalid source_type '{data['source_type']}'"}), 400
    if "source_url" in data:
        camera.source_url = str(data["source_url"]).strip()
    try:
        if "latitude" in data:
            camera.latitude = float(data["latitude"])
        if "longitude" in data:
            camera.longitude = float(data["longitude"])
        if "capacity" in data:
            camera.capacity = max(1, int(data["capacity"]))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric values"}), 400

    db.session.commit()
    return jsonify({"message": "Camera updated successfully", "camera": camera.to_dict()}), 200


@camera_bp.route("/<int:camera_id>", methods=["DELETE"])
@roles_required("ADMIN")
def delete_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    stream_manager.stop_camera_stream(camera_id)

    db.session.delete(camera)
    db.session.commit()
    return jsonify({"message": "Camera deleted successfully"}), 200


@camera_bp.route("/<int:camera_id>/start", methods=["POST"])
@roles_required("ADMIN", "OPERATOR")
def start_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    socketio = current_app.extensions.get("socketio")
    app_instance = current_app._get_current_object()

    stream_manager.start_camera_stream(
        camera.id,
        camera.source_type.value,
        camera.source_url,
        camera.capacity,
        socketio=socketio,
        app=app_instance,
        camera_name=camera.name,
    )

    camera.status = CameraStatus.PROCESSING
    db.session.commit()

    return jsonify({"message": f"Camera #{camera_id} processing started", "camera": camera.to_dict()}), 200


@camera_bp.route("/<int:camera_id>/stop", methods=["POST"])
@roles_required("ADMIN", "OPERATOR")
def stop_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    stream_manager.stop_camera_stream(camera_id)

    camera.status = CameraStatus.OFFLINE
    db.session.commit()

    socketio = current_app.extensions.get("socketio")
    if socketio:
        socketio.emit("camera_status", {"camera_id": camera_id, "status": CameraStatus.OFFLINE.value})

    return jsonify({"message": f"Camera #{camera_id} processing stopped", "camera": camera.to_dict()}), 200


@camera_bp.route("/<int:camera_id>/stream", methods=["GET"])
@token_required
def video_stream(camera_id):
    """
    Returns an MJPEG HTTP Stream for live webcam / video display in frontend <img src="..." />.
    Auto-starts processing stream thread if not already running.
    """
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    socketio = current_app.extensions.get("socketio")
    app_instance = current_app._get_current_object()

    thread = stream_manager.start_camera_stream(
        camera.id,
        camera.source_type.value,
        camera.source_url,
        camera.capacity,
        socketio=socketio,
        app=app_instance,
        camera_name=camera.name,
    )

    # Wait briefly for source open / first frame so unavailable cameras fail fast with 503
    deadline = time.time() + 5.0
    while time.time() < deadline:
        if thread.has_error:
            return jsonify({"error": f"Camera source '{camera.source_url}' is unavailable"}), 503
        if stream_manager.get_stream_frame(camera_id):
            break
        if not thread.is_alive() and not thread.is_running:
            return jsonify({"error": f"Camera source '{camera.source_url}' stopped unexpectedly"}), 503
        time.sleep(0.1)

    def generate():
        idle_checks = 0
        while True:
            jpeg_bytes = stream_manager.get_stream_frame(camera_id)
            if jpeg_bytes:
                idle_checks = 0
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpeg_bytes + b"\r\n"
                )
            else:
                idle_checks += 1
                if not stream_manager.is_stream_active(camera_id) and idle_checks > 10:
                    break
            if not stream_manager.is_stream_active(camera_id):
                break
            time.sleep(0.04)

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")
