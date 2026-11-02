"""
routes/auth.py
--------------
Handles registration, login, logout and "who am I".

Every route accepts BOTH:
  - JSON body  (Postman, fetch/axios, mobile apps)
  - Form data  (your HTML <form> in Phase 8)

...so you never have to rewrite these routes later.
"""

import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required
from sqlalchemy.exc import IntegrityError

from middlewares.auth_middleware import get_current_user
from models import User, db
from models.user import USER_ROLES

auth_bp = Blueprint("auth", __name__)


# ---------------------------------------------------------------------------
# CONSTANTS & SMALL HELPERS
# ---------------------------------------------------------------------------
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

MIN_PASSWORD_LENGTH = 6

# bcrypt silently truncates anything past 72 BYTES and Flask-Bcrypt
# raises an error. We validate early so users get a clear message.
MAX_PASSWORD_BYTES = 72


def _read_input() -> dict:
    """
    Read the request body whether the client sent JSON or a form.
    Returns a plain dict either way.
    """
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        return data
    return request.form.to_dict()


def _make_token(user: User) -> str:
    """
    Build the JWT.

    Flask-JWT-Extended always stores the identity under the "sub" claim
    and REQUIRES it to be a string, so we use str(user.id).

    Our custom claims (role, user_id, name, email) sit alongside it,
    so the frontend can read the role without an extra API call.
    """
    additional_claims = {
        "user_id": user.id,
        "role": user.role,
        "name": user.name,
        "email": user.email,
    }
    return create_access_token(
        identity=str(user.id),
        additional_claims=additional_claims,
    )


def _validate_registration(name, email, password, role) -> list:
    """Collect every problem at once so the user fixes them in one go."""
    errors = []

    if not name:
        errors.append("Name is required.")
    elif len(name) > 100:
        errors.append("Name must be 100 characters or fewer.")

    if not email:
        errors.append("Email is required.")
    elif not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address.")

    if not password:
        errors.append("Password is required.")
    elif len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    elif len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        errors.append("Password is too long (max 72 bytes).")

    if role not in USER_ROLES:
        errors.append(f"Role must be one of: {', '.join(USER_ROLES)}.")

    return errors


# ---------------------------------------------------------------------------
# GET /auth/register  ->  (Phase 8 will render register.html here)
# ---------------------------------------------------------------------------
@auth_bp.get("/register")
def register_page():
    return (
        jsonify(
            {
                "message": "Registration endpoint is live.",
                "how_to_use": "Send a POST request with JSON: "
                "{ name, email, password, role }",
                "allowed_roles": list(USER_ROLES),
            }
        ),
        200,
    )


# ---------------------------------------------------------------------------
# POST /auth/register
# ---------------------------------------------------------------------------
@auth_bp.post("/register")
def register():
    data = _read_input()

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "patient")).strip().lower()

    # --- 1. Validate ---
    errors = _validate_registration(name, email, password, role)
    if errors:
        return jsonify({"message": "Validation failed.", "errors": errors}), 400

    # --- 2. Duplicate email check (friendly message before hitting the DB) ---
    if User.query.filter_by(email=email).first():
        return jsonify({"message": "An account with this email already exists."}), 409

    # --- 3. Create the user ---
    user = User(name=name, email=email, role=role)
    user.set_password(password)  # bcrypt hash happens here

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        # Race condition: someone registered the same email a millisecond ago
        db.session.rollback()
        return jsonify({"message": "An account with this email already exists."}), 409

    # --- 4. Log them in immediately by returning a token ---
    token = _make_token(user)

    return (
        jsonify(
            {
                "message": "Registration successful.",
                "access_token": token,
                "user": user.to_dict(),
            }
        ),
        201,
    )


# ---------------------------------------------------------------------------
# GET /auth/login  ->  (Phase 8 will render login.html here)
# ---------------------------------------------------------------------------
@auth_bp.get("/login")
def login_page():
    return (
        jsonify(
            {
                "message": "Login endpoint is live.",
                "how_to_use": "Send a POST request with JSON: { email, password }",
            }
        ),
        200,
    )


# ---------------------------------------------------------------------------
# POST /auth/login
# ---------------------------------------------------------------------------
@auth_bp.post("/login")
def login():
    data = _read_input()

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"message": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()

    # SECURITY: we return the SAME message whether the email is unknown
    # or the password is wrong. This stops attackers from discovering
    # which emails are registered.
    if user is None or not user.check_password(password):
        return jsonify({"message": "Invalid email or password."}), 401

    token = _make_token(user)

    return (
        jsonify(
            {
                "message": "Login successful.",
                "access_token": token,
                "user": user.to_dict(),
            }
        ),
        200,
    )


# ---------------------------------------------------------------------------
# POST /auth/logout
# ---------------------------------------------------------------------------
@auth_bp.post("/logout")
@jwt_required()
def logout():
    """
    We deliberately do NOT use a token blacklist (your spec says no).

    Because JWTs are stateless, the server cannot "delete" a token.
    The frontend simply removes it from localStorage, and the token
    becomes useless once the user closes the tab / clears storage.
    """
    return jsonify({"message": "Logged out successfully. Please delete the token on the client."}), 200


# ---------------------------------------------------------------------------
# GET /auth/me   (bonus — very useful for the frontend)
# ---------------------------------------------------------------------------
@auth_bp.get("/me")
@jwt_required()
def me():
    """
    Returns the profile of whoever owns the token.
    Great for testing that your token actually works.
    """
    user = get_current_user()

    if user is None:
        # Token is valid but the user row was deleted from the DB
        return jsonify({"message": "User no longer exists."}), 404

    return jsonify({"user": user.to_dict()}), 200