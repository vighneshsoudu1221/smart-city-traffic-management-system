from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from sqlalchemy import func
from app.models.traffic_record import TrafficRecord
from app.models.alert import Alert
from app.database import db
from app.utils.auth import token_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.route("", methods=["GET"])
@token_required
def get_analytics():
    range_type = request.args.get("range", "7days").lower()
    camera_id = request.args.get("camera_id", type=int)
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    now = datetime.now()
    if range_type == "today":
        start_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = now
    elif range_type == "yesterday":
        end_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start_time = end_time - timedelta(days=1)
    elif range_type == "30days":
        start_time = now - timedelta(days=30)
        end_time = now
    elif range_type == "custom" and start_date_str and end_date_str:
        try:
            start_time = datetime.fromisoformat(start_date_str)
            end_time = datetime.fromisoformat(end_date_str)
            if len(end_date_str) == 10:
                end_time = end_time.replace(hour=23, minute=59, second=59)
        except ValueError:
            start_time = now - timedelta(days=7)
            end_time = now
    else:
        start_time = now - timedelta(days=7)
        end_time = now

    query = db.session.query(
        func.avg(TrafficRecord.total_vehicles),
        func.max(TrafficRecord.total_vehicles),
        func.avg(TrafficRecord.density),
        func.max(TrafficRecord.density),
        func.sum(TrafficRecord.cars),
        func.sum(TrafficRecord.motorcycles),
        func.sum(TrafficRecord.buses),
        func.sum(TrafficRecord.trucks),
        func.sum(TrafficRecord.bicycles),
    ).filter(TrafficRecord.timestamp >= start_time, TrafficRecord.timestamp <= end_time)

    if camera_id:
        query = query.filter(TrafficRecord.camera_id == camera_id)

    stats = query.first()

    avg_vehicles = round(float(stats[0] or 0.0), 1)
    max_vehicles = int(stats[1] or 0)
    avg_density = round(float(stats[2] or 0.0), 1)
    max_density = round(float(stats[3] or 0.0), 1)

    vehicle_distribution = {
        "cars": int(stats[4] or 0),
        "motorcycles": int(stats[5] or 0),
        "buses": int(stats[6] or 0),
        "trucks": int(stats[7] or 0),
        "bicycles": int(stats[8] or 0),
    }

    alert_query = Alert.query.filter(
        Alert.timestamp >= start_time,
        Alert.timestamp <= end_time,
    )
    if camera_id:
        alert_query = alert_query.filter(Alert.camera_id == camera_id)
    congestion_events = alert_query.count()

    hourly_records = db.session.query(
        TrafficRecord.timestamp,
        TrafficRecord.total_vehicles,
        TrafficRecord.density,
        TrafficRecord.congestion_level,
    ).filter(
        TrafficRecord.timestamp >= start_time,
        TrafficRecord.timestamp <= end_time,
    )
    if camera_id:
        hourly_records = hourly_records.filter(TrafficRecord.camera_id == camera_id)

    records_list = hourly_records.order_by(TrafficRecord.timestamp.asc()).all()
    chart_data = [{
        "time": r[0].strftime("%m/%d %H:%M") if r[0] else "",
        "total_vehicles": r[1],
        "density": round(r[2], 1),
        "congestion": r[3].value if hasattr(r[3], "value") else str(r[3]),
    } for r in records_list]

    peak_record = max(records_list, key=lambda x: x[1]) if records_list else None
    peak_time_str = peak_record[0].strftime("%Y-%m-%d %H:%M") if peak_record and peak_record[0] else "N/A"

    return jsonify({
        "range": range_type,
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat(),
        "summary": {
            "avg_vehicles": avg_vehicles,
            "max_vehicles": max_vehicles,
            "avg_density": avg_density,
            "max_density": max_density,
            "peak_traffic_time": peak_time_str,
            "congestion_events": congestion_events,
        },
        "vehicle_distribution": vehicle_distribution,
        "chart_data": chart_data,
    }), 200
