from pathlib import Path
from datetime import datetime
from flask import Blueprint, abort, current_app, jsonify, render_template, send_from_directory
from ..models import Profile
from ..services.portfolio_page import PortfolioPageService
public_bp = Blueprint('public', __name__)

@public_bp.get('/')
def index():
    return render_template('public/index.html', **PortfolioPageService.get_page_data(),
                           current_year=datetime.now().year)

@public_bp.get('/cv')
def download_cv():
    profile = Profile.get_primary()
    filename = profile.cv_filename if profile else None
    if not filename or not filename.startswith('cv/') or len(Path(filename).parts) != 2:
        abort(404)
    return send_from_directory(Path(current_app.config['UPLOAD_FOLDER']) / 'cv', Path(filename).name,
                               as_attachment=True, download_name='CV.pdf', mimetype='application/pdf')

@public_bp.get('/uploads/<path:filename>')
def uploaded_file(filename):
    """Only image folders are public; CV files remain available through the download route."""
    parts = Path(filename).parts
    if len(parts) != 2 or parts[0] not in {'profile', 'project', 'education'}:
        abort(404)
    if Path(parts[1]).suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}: abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename, conditional=True)

@public_bp.get('/api/profile')
def profile_data():
    profile = Profile.get_primary()
    if not profile: return jsonify({'profile': None})
    return jsonify({'profile': {'full_name': profile.full_name, 'headline': profile.headline, 'introduction': profile.introduction}})

@public_bp.get('/health')
def health(): return jsonify({'status': 'ok'})
