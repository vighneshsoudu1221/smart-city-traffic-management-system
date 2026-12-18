from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from app.models.alert import Alert, AlertStatus, AlertSeverity
from app.database import db
from app.utils.auth import token_required, roles_required

alert_bp = Blueprint("alert", __name__, url_prefix="/api/alerts")


@alert_bp.route("", methods=["GET"])
@token_required
def get_alerts():
    status_filter = request.args.get("status")
    severity_filter = request.args.get("severity")
    camera_id = request.args.get("camera_id", type=int)

    query = Alert.query
    if status_filter:
        try:
            query = query.filter_by(status=AlertStatus[status_filter.upper()])
        except KeyError:
            return jsonify({"error": f"Invalid status filter '{status_filter}'"}), 400
    if severity_filter:
        try:
            query = query.filter_by(severity=AlertSeverity[severity_filter.upper()])
        except KeyError:
            return jsonify({"error": f"Invalid severity filter '{severity_filter}'"}), 400
    if camera_id:
        query = query.filter_by(camera_id=camera_id)

    alerts = query.order_by(Alert.timestamp.desc()).all()
    return jsonify({"alerts": [a.to_dict() for a in alerts]}), 200


@alert_bp.route("/<int:alert_id>/resolve", methods=["POST"])
@roles_required("ADMIN", "OPERATOR")
def resolve_alert(alert_id):
    alert = Alert.query.get(alert_id)
    if not alert:
        return jsonify({"error": "Alert not found"}), 404

    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.utcnow()
    db.session.commit()

    socketio = current_app.extensions.get("socketio")
    if socketio:
        socketio.emit("alert_updated", alert.to_dict())

    return jsonify({"message": "Alert marked as resolved", "alert": alert.to_dict()}), 200


@alert_bp.route("/resolve-all", methods=["POST"])
@roles_required("ADMIN", "OPERATOR")
def resolve_all_alerts():
    active_alerts = Alert.query.filter_by(status=AlertStatus.ACTIVE).all()
    now = datetime.utcnow()
    for a in active_alerts:
        a.status = AlertStatus.RESOLVED
        a.resolved_at = now
    db.session.commit()

    socketio = current_app.extensions.get("socketio")
    if socketio:
        for a in active_alerts:
            socketio.emit("alert_updated", a.to_dict())

    return jsonify({"message": f"{len(active_alerts)} alerts marked as resolved"}), 200
