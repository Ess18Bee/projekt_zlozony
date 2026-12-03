from functools import wraps
from flask import jsonify
from flask_login import current_user


def role_required(*allowed_roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({"error": "Authentication required"}), 401

            if current_user.role not in allowed_roles:
                return jsonify({"error": "Access denied"}), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator