"""
routes/__init__.py
------------------
One central place that registers every blueprint.
When you add Phase 3-6 blueprints later, you only edit THIS file.
"""


def register_blueprints(app):
    """Attach every Blueprint to the Flask app with its URL prefix."""

    # ---- Phase 2 ----
    from routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # ---- Phase 3 (uncomment when you build them) ----
    # from routes.admin import admin_bp
    # app.register_blueprint(admin_bp, url_prefix="/admin")
    #
    # from routes.doctor import doctor_bp
    # app.register_blueprint(doctor_bp, url_prefix="/doctor")
    #
    # from routes.patient import patient_bp
    # app.register_blueprint(patient_bp, url_prefix="/patient")