"""
app.py
------
Entry point. Uses the "Application Factory" pattern:
all setup lives inside create_app() so we can create
test versions of the app later without side effects.
"""

import click
from flask import Flask, jsonify

from config import Config
from middlewares.auth_middleware import register_jwt_error_handlers
from models import bcrypt, db, jwt, migrate, User  # noqa: F401  (User needed by migrate)
from routes import register_blueprints


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # ---------- 1. Connect extensions to THIS app ----------
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)

    # ---------- 2. Friendly JSON errors for bad tokens ----------
    register_jwt_error_handlers(jwt)

    # ---------- 3. All blueprints ----------
    register_blueprints(app)

    # ---------- 4. Root route (health check) ----------
    @app.route("/")
    def index():
        return jsonify(
            {
                "app": "Hospital Appointment & Patient Record System",
                "status": "running",
                "phase": "Phase 2 — Authentication complete",
                "endpoints": {
                    "register": "POST /auth/register",
                    "login": "POST /auth/login",
                    "logout": "POST /auth/logout",
                    "me": "GET /auth/me",
                },
            }
        )

    # ---------- 5. Handy CLI command to create an admin ----------
    @app.cli.command("create-admin")
    @click.option("--name", default="Super Admin", help="Admin full name")
    @click.option("--email", default="admin@hospital.com", help="Admin email")
    @click.option("--password", default="admin123", help="Admin password")
    def create_admin(name, email, password):
        """Create an admin account from the terminal:  flask create-admin"""
        existing = User.query.filter_by(email=email.lower()).first()
        if existing:
            click.echo(f"⚠️  User with email {email} already exists.")
            return

        admin = User(name=name, email=email.lower(), role="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"✅ Admin created: {email}  (password: {password})")

    return app


# Gunicorn on Render looks for this exact name: app:app
app = create_app()


if __name__ == "__main__":
    # debug=True gives auto-reload + detailed error pages while learning.
    # NEVER use debug=True in production.
    app.run(debug=True, port=5000)