"""
middlewares/__init__.py
-----------------------
Marks this folder as a Python package and re-exports the helpers
so routes can write short imports:

    from middlewares import role_required
instead of
    from middlewares.auth_middleware import role_required
"""

from middlewares.auth_middleware import (  # noqa: F401
    admin_required,
    current_user_id,
    doctor_required,
    get_current_user,
    patient_required,
    register_jwt_error_handlers,
    role_required,
)

__all__ = [
    "role_required",
    "admin_required",
    "doctor_required",
    "patient_required",
    "current_user_id",
    "get_current_user",
    "register_jwt_error_handlers",
]