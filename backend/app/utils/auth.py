from functools import wraps
from flask import request, jsonify, g
from app.models.user import User


def get_token_from_request():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    token_param = request.args.get("token")
    if token_param:
        return token_param.strip()
    return None


def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = get_token_from_request()
        if not token:
            return jsonify({"error": "Authentication token is required"}), 401

        payload = User.decode_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired token"}), 401

        user = User.query.get(payload.get("id"))
        if not user or user.status != "ACTIVE":
            return jsonify({"error": "User account not found or inactive"}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles):
    normalized = {r.upper() for r in allowed_roles}

    def decorator(fn):
        @wraps(fn)
        @token_required
        def wrapper(*args, **kwargs):
            user_role = (
                g.current_user.role.value
                if hasattr(g.current_user.role, "value")
                else str(g.current_user.role)
            ).upper()
            if user_role not in normalized:
                return jsonify({"error": "Insufficient permissions for this action"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
