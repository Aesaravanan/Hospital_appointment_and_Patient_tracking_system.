"""
models/__init__.py
------------------
Creates the extension objects ONCE, so every other file can import
the same instance. Importing the same object everywhere is what keeps
Flask from complaining about "working outside of application context".
"""

from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# These are NOT yet connected to any Flask app.
# app.py will call db.init_app(app) etc. inside create_app().
db = SQLAlchemy()
bcrypt = Bcrypt()
jwt = JWTManager()
migrate = Migrate()

# Import models at the BOTTOM so that:
#   1. db/bcrypt already exist when user.py imports them
#   2. Flask-Migrate can "see" every model for auto-generated migrations
from models.user import User  # noqa: E402,F401

__all__ = ["db", "bcrypt", "jwt", "migrate", "User"]