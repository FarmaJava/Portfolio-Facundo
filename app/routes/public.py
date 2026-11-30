from flask import Blueprint, jsonify
from ..models import Profile
public_bp = Blueprint('public', __name__)
@public_bp.get('/health')
def health(): return jsonify({'status': 'ok'})
@public_bp.get('/api/profile')
def profile_data():
    """Minimal backend read endpoint; public page templates are deferred to Stage 3."""
    p = Profile.get_primary()
    if not p: return jsonify({'profile': None})
    return jsonify({'profile': {'full_name': p.full_name, 'headline': p.headline, 'introduction': p.introduction}})
