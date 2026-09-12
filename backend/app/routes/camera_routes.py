import time
from flask import Blueprint, request, jsonify, Response, current_app
from app.models.camera import Camera, CameraStatus, SourceType
from app.services.video_processor import stream_manager
from app.database import db

camera_bp = Blueprint("camera", __name__, url_prefix="/api/cameras")

@camera_bp.route("", methods=["GET"])
def get_cameras():
    cameras = Camera.query.all()
    return jsonify({"cameras": [c.to_dict() for c in cameras]}), 200

@camera_bp.route("/<int:camera_id>", methods=["GET"])
def get_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404
    return jsonify({"camera": camera.to_dict()}), 200

@camera_bp.route("", methods=["POST"])
def create_camera():
    data = request.get_json() or {}
    name = data.get("name")
    location = data.get("location")
    source_type_str = data.get("source_type", "WEBCAM").upper()
    source_url = data.get("source_url", "0")
    latitude = float(data.get("latitude", 40.7128))
    longitude = float(data.get("longitude", -74.0060))
    capacity = int(data.get("capacity", 35))

    if not name or not location:
        return jsonify({"error": "Camera name and location are required"}), 400

    try:
        source_type = SourceType[source_type_str]
    except KeyError:
        source_type = SourceType.WEBCAM

    camera = Camera(
        name=name,
        location=location,
        source_type=source_type,
        source_url=source_url,
        latitude=latitude,
        longitude=longitude,
        capacity=capacity,
        status=CameraStatus.OFFLINE
    )
    db.session.add(camera)
    db.session.commit()

    return jsonify({"message": "Camera created successfully", "camera": camera.to_dict()}), 201

@camera_bp.route("/<int:camera_id>", methods=["PUT"])
def update_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    data = request.get_json() or {}
    camera.name = data.get("name", camera.name)
    camera.location = data.get("location", camera.location)
    if "source_type" in data:
        try:
            camera.source_type = SourceType[data["source_type"].upper()]
        except KeyError:
            pass
    if "source_url" in data:
        camera.source_url = str(data["source_url"])
    if "latitude" in data:
        camera.latitude = float(data["latitude"])
    if "longitude" in data:
        camera.longitude = float(data["longitude"])
    if "capacity" in data:
        camera.capacity = int(data["capacity"])

    db.session.commit()
    return jsonify({"message": "Camera updated successfully", "camera": camera.to_dict()}), 200

@camera_bp.route("/<int:camera_id>", methods=["DELETE"])
def delete_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    # Stop stream if running
    stream_manager.stop_camera_stream(camera_id)

    db.session.delete(camera)
    db.session.commit()
    return jsonify({"message": "Camera deleted successfully"}), 200

@camera_bp.route("/<int:camera_id>/start", methods=["POST"])
def start_camera(camera_id):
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
        app=app_instance
    )

    camera.status = CameraStatus.PROCESSING
    db.session.commit()

    return jsonify({"message": f"Camera #{camera_id} processing started", "camera": camera.to_dict()}), 200

@camera_bp.route("/<int:camera_id>/stop", methods=["POST"])
def stop_camera(camera_id):
    camera = Camera.query.get(camera_id)
    if not camera:
        return jsonify({"error": "Camera not found"}), 404

    stream_manager.stop_camera_stream(camera_id)

    camera.status = CameraStatus.OFFLINE
    db.session.commit()

    return jsonify({"message": f"Camera #{camera_id} processing stopped", "camera": camera.to_dict()}), 200

@camera_bp.route("/<int:camera_id>/stream", methods=["GET"])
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

    stream_manager.start_camera_stream(
        camera.id,
        camera.source_type.value,
        camera.source_url,
        camera.capacity,
        socketio=socketio,
        app=app_instance
    )

    def generate():
        while True:
            jpeg_bytes = stream_manager.get_stream_frame(camera_id)
            if jpeg_bytes:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg_bytes + b'\r\n')
            time.sleep(0.04) # ~25 fps stream feed

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')
