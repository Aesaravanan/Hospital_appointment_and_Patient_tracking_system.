"""
middlewares/auth_middleware.py
------------------------------
Two jobs:

1. `@role_required('admin')` — a custom decorator that blocks users
   whose JWT role is not in the allowed list.

2. Friendly JSON error messages when a token is missing / expired /
   tampered with (instead of Flask's default HTML error page).
"""

from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from models import db


# ---------------------------------------------------------------------------
# 1. ROLE-BASED ACCESS CONTROL
# ---------------------------------------------------------------------------
def role_required(*allowed_roles: str):
    """
    Usage:

        @app.route("/admin/doctors")
        @role_required("admin")
        def list_doctors():
            ...

        @app.route("/shared")
        @role_required("admin", "doctor")     # multiple roles allowed
        def shared():
            ...

    How it works, step by step:
      1. @jwt_required() runs first -> checks the token exists and is valid.
         If not, Flask-JWT-Extended returns 401 before our code runs.
      2. We read the "role" claim we put inside the token at login time.
      3. If the role is not allowed -> 403 Forbidden.
      4. Otherwise the real route function runs.
    """

    def decorator(fn):
        @wraps(fn)                # keeps the original function's name/docstring
        @jwt_required()           # MUST be applied to the wrapper, not the caller
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role")

            if user_role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "message": "You do not have permission to access this resource.",
                            "your_role": user_role,
                            "required_roles": list(allowed_roles),
                        }
                    ),
                    403,
                )

            return fn(*args, **kwargs)

        return wrapper

    return decorator


# Ready-made shortcuts so you don't repeat strings everywhere.
# Usage: @admin_required
admin_required = role_required("admin")
doctor_required = role_required("doctor")
patient_required = role_required("patient")


# ---------------------------------------------------------------------------
# 2. CURRENT USER HELPERS
# ---------------------------------------------------------------------------
def current_user_id():
    """
    Reads the logged-in user's id from the token.
    Flask-JWT-Extended stores it as a STRING (JWT spec requires it),
    so we convert back to int. Returns None if nobody is logged in.
    """
    identity = get_jwt_identity()
    if identity is None:
        return None
    try:
        return int(identity)
    except (TypeError, ValueError):
        return None


def get_current_user():
    """
    Returns the full User object for the logged-in user, or None.

    NOTE: only call this inside a route protected by @jwt_required()
    or @role_required(...), otherwise it returns None.
    """
    from models import User  # local import avoids a circular import

    user_id = current_user_id()
    if user_id is None:
        return None

    # db.session.get() is the modern SQLAlchemy 2.0 way to fetch by primary key
    return db.session.get(User, user_id)


# ---------------------------------------------------------------------------
# 3. NICE JSON ERROR MESSAGES FOR BAD TOKENS
# ---------------------------------------------------------------------------
def register_jwt_error_handlers(jwt_manager):
    """
    Called once from create_app().
    Without these, an expired token gives a confusing HTML 401 page.
    With them, your frontend always receives clean JSON it can parse.
    """

    @jwt_manager.expired_token_loader
    def handle_expired_token(jwt_header, jwt_payload):
        return jsonify({"message": "Your session has expired. Please log in again."}), 401

    @jwt_manager.invalid_token_loader
    def handle_invalid_token(reason):
        return jsonify({"message": "Invalid token.", "error": reason}), 401

    @jwt_manager.unauthorized_loader
    def handle_missing_token(reason):
        return (
            jsonify(
                {
                    "message": "Authorization token is missing.",
                    "error": reason,
                    "hint": "Add header: Authorization: Bearer <your_token>",
                }
            ),
            401,
        )

    @jwt_manager.revoked_token_loader
    def handle_revoked_token(jwt_header, jwt_payload):
        return jsonify({"message": "This token has been revoked."}), 401