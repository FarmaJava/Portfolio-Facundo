from flask import Blueprint, jsonify
from flask_login import login_required, current_user
admin_bp = Blueprint('admin', __name__)
@admin_bp.get('/')
@login_required
def index():
    # Backend-only endpoint until the dashboard UI stage.
    return jsonify({'status': 'authenticated', 'administrator': current_user.username, 'message': 'API administrativa base disponible.'})
