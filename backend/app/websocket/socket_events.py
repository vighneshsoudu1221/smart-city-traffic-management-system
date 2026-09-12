from flask_socketio import emit
from flask import request

def register_socket_events(socketio):
    @socketio.on("connect")
    def handle_connect():
        print(f"[WebSocket] Client connected: {request.sid}")
        emit("system_status", {"status": "connected", "message": "WebSocket connection established."})

    @socketio.on("disconnect")
    def handle_disconnect():
        print(f"[WebSocket] Client disconnected: {request.sid}")

    @socketio.on("subscribe_camera")
    def handle_subscribe_camera(data):
        camera_id = data.get("camera_id")
        print(f"[WebSocket] Client {request.sid} subscribed to Camera #{camera_id}")
        emit("system_status", {"status": "subscribed", "camera_id": camera_id})
