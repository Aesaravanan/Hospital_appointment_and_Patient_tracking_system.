"""
models/user.py
--------------
Python class that represents the `users` table.

SQLAlchemy turns this class into SQL for us — we never write
CREATE TABLE by hand.
"""

from models import bcrypt, db

# Single source of truth for allowed roles.
# Used by the model, by the register route, and by the decorator.
USER_ROLES = ("admin", "doctor", "patient")


class User(db.Model):
    __tablename__ = "users"

    # ---------- Columns ----------
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)

    # 255 chars because a bcrypt hash is always exactly 60 characters —
    # 255 leaves comfortable room and matches the schema you designed.
    password = db.Column(db.String(255), nullable=False)

    role = db.Column(
        db.Enum(*USER_ROLES, name="user_roles"),
        nullable=False,
        default="patient",
    )

    # server_default=db.func.now() makes the DATABASE fill this in,
    # exactly like `DEFAULT CURRENT_TIMESTAMP` in your SQL schema.
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    # ---------- Password helpers ----------
    def set_password(self, raw_password: str) -> None:
        """
        Hash a plain-text password and store the hash.
        bcrypt.generate_password_hash returns bytes, so we .decode()
        it to a normal string before saving to MySQL.
        """
        self.password = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        """
        Compare a plain-text password against the stored hash.
        Returns True / False — never the hash itself.
        """
        return bcrypt.check_password_hash(self.password, raw_password)

    # ---------- Serialization ----------
    def to_dict(self) -> dict:
        """Safe dictionary for API responses. NEVER include password."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        """Helps when debugging in the terminal."""
        return f"<User id={self.id} email={self.email} role={self.role}>"