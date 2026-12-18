from flask import Blueprint, request, jsonify
from app.models.user import User, UserRole
from app.database import db
from app.utils.auth import get_token_from_request, token_required
from werkzeug.security import generate_password_hash

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password"}), 401

    token = user.generate_token()
    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": user.to_dict(),
    }), 200


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    requested_role = str(data.get("role", "VIEWER")).upper()

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    existing = User.query.filter_by(email=email).first()
    if existing:
        return jsonify({"error": "Email is already registered"}), 400

    # Only an authenticated ADMIN can assign privileged roles; self-signup defaults to VIEWER
    role = UserRole.VIEWER
    token_str = get_token_from_request()
    if token_str:
        caller_payload = User.decode_token(token_str)
        if caller_payload and caller_payload.get("role") == "ADMIN":
            try:
                role = UserRole[requested_role]
            except KeyError:
                role = UserRole.VIEWER

    user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role=role,
    )
    db.session.add(user)
    db.session.commit()

    token = user.generate_token()
    return jsonify({
        "message": "User registered successfully",
        "token": token,
        "user": user.to_dict(),
    }), 201


@auth_bp.route("/me", methods=["GET"])
@token_required
def get_current_user():
    from flask import g
    return jsonify({"user": g.current_user.to_dict()}), 200
