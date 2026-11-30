from urllib.parse import urljoin, urlsplit
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from ..extensions import db
from ..models import User
from ..forms import LoginForm

auth_bp = Blueprint('auth', __name__)

def safe_next_url(target):
    """Accept only same-origin absolute paths; reject scheme-relative and backslash URLs."""
    if not target or not target.startswith('/') or target.startswith('//'):
        return None
    if any(character in target for character in ('\\', '\r', '\n', '\t')):
        return None
    base = urlsplit(request.host_url)
    candidate = urlsplit(urljoin(request.host_url, target))
    if candidate.scheme not in {'http', 'https'} or candidate.netloc != base.netloc:
        return None
    return target

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('admin.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter(db.func.lower(User.username) == form.username.data.strip().lower()).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user, remember=False, fresh=True)
            return redirect(safe_next_url(request.args.get('next')) or url_for('admin.index'))
        flash('Usuario o contraseña incorrectos.', 'error')
    return render_template('auth/login.html', form=form)

@auth_bp.post('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada.', 'success')
    return redirect(url_for('auth.login'))
