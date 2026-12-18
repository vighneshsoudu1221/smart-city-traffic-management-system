import csv
import io
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, Response
from sqlalchemy import func
from app.models.traffic_record import TrafficRecord
from app.models.camera import Camera
from app.services.video_processor import stream_manager
from app.database import db
from app.utils.auth import token_required

traffic_bp = Blueprint("traffic", __name__, url_prefix="/api/traffic")


@traffic_bp.route("/live", methods=["GET"])
@token_required
def get_live_traffic():
    camera_id = request.args.get("camera_id", type=int, default=1)
    telemetry = stream_manager.get_stream_telemetry(camera_id)

    if not telemetry:
        latest_record = (
            TrafficRecord.query.filter_by(camera_id=camera_id)
            .order_by(TrafficRecord.timestamp.desc())
            .first()
        )
        if latest_record:
            return jsonify(latest_record.to_dict()), 200
        return jsonify({
            "camera_id": camera_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "vehicles": {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0, "bicycle": 0},
            "total": 0,
            "cumulative_unique": 0,
            "density": 0.0,
            "congestion": "LOW",
        }), 200

    return jsonify(telemetry), 200


@traffic_bp.route("/history", methods=["GET"])
@token_required
def get_traffic_history():
    camera_id = request.args.get("camera_id", type=int)
    limit = min(max(1, request.args.get("limit", type=int, default=50)), 1000)

    query = TrafficRecord.query
    if camera_id:
        query = query.filter_by(camera_id=camera_id)

    records = query.order_by(TrafficRecord.timestamp.desc()).limit(limit).all()
    return jsonify({"records": [r.to_dict() for r in reversed(records)]}), 200


@traffic_bp.route("/export", methods=["GET"])
@token_required
def export_traffic_history():
    camera_id = request.args.get("camera_id", type=int)
    limit = min(max(1, request.args.get("limit", type=int, default=500)), 5000)

    query = TrafficRecord.query
    if camera_id:
        query = query.filter_by(camera_id=camera_id)

    records = query.order_by(TrafficRecord.timestamp.desc()).limit(limit).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Timestamp", "Camera ID", "Camera Name", "Total Vehicles",
        "Cars", "Motorcycles", "Buses", "Trucks", "Bicycles", "Density (%)", "Congestion Level"
    ])
    for rec in reversed(records):
        d = rec.to_dict()
        writer.writerow([
            d["id"], d["timestamp"], d["camera_id"], d["camera_name"],
            d["total_vehicles"], d["cars"], d["motorcycles"], d["buses"],
            d["trucks"], d["bicycles"], d["density"], d["congestion_level"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=traffic_history.csv"},
    )


@traffic_bp.route("/summary", methods=["GET"])
@token_required
def get_traffic_summary():
    """Returns aggregated traffic statistics across all cameras for dashboard KPIs."""
    total_cameras = Camera.query.count()
    online_cameras = Camera.query.filter(Camera.status.in_(["ONLINE", "PROCESSING"])).count()

    one_hour_ago = datetime.now() - timedelta(hours=1)

    recent_stats = db.session.query(
        func.sum(TrafficRecord.total_vehicles),
        func.sum(TrafficRecord.cars),
        func.sum(TrafficRecord.motorcycles),
        func.sum(TrafficRecord.buses),
        func.sum(TrafficRecord.trucks),
        func.sum(TrafficRecord.bicycles),
        func.avg(TrafficRecord.density),
    ).filter(TrafficRecord.timestamp >= one_hour_ago).first()

    total_vehicles = int(recent_stats[0] or 0)
    cars = int(recent_stats[1] or 0)
    motorcycles = int(recent_stats[2] or 0)
    buses = int(recent_stats[3] or 0)
    trucks = int(recent_stats[4] or 0)
    bicycles = int(recent_stats[5] or 0)
    avg_density = round(float(recent_stats[6] or 0.0), 1)

    latest_rec = TrafficRecord.query.order_by(TrafficRecord.timestamp.desc()).first()
    congestion = latest_rec.congestion_level.value if latest_rec else "LOW"

    return jsonify({
        "total_cameras": total_cameras,
        "online_cameras": online_cameras,
        "total_vehicles": total_vehicles,
        "cars": cars,
        "motorcycles": motorcycles,
        "buses": buses,
        "trucks": trucks,
        "bicycles": bicycles,
        "avg_density": avg_density,
        "overall_congestion": congestion,
    }), 200
