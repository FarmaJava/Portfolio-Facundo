from flask import Blueprint, current_app
from flask_login import current_user
from ...extensions import csrf, login_manager

admin_bp = Blueprint('admin', __name__)
csrf.exempt(admin_bp)

@admin_bp.before_request
def require_admin_login():
    # Authenticate first, then validate CSRF on every authenticated admin request.
    # This makes anonymous requests consistently redirect to login while keeping POST protection.
    if not current_user.is_authenticated:
        return login_manager.unauthorized()
    if current_app.testing and not current_app.config.get('WTF_CSRF_ENABLED', True):
        return None
    csrf.protect()

from . import views  # noqa: E402,F401; register route handlers
