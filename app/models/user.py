"""Administrator account model; public registration is intentionally absent."""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import re
from ..extensions import db, login_manager
from .base import TimestampedEntity

class User(UserMixin, TimestampedEntity):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    _password_hash = db.Column('password_hash', db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    def __init__(self, username, password=None, **kwargs):
        super().__init__(**kwargs)
        normalized_username = (username or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9_.-]{1,80}', normalized_username):
            raise ValueError('El usuario solo puede contener letras ASCII, números, punto, guion y guion bajo.')
        self.username = normalized_username
        if password:
            self.set_password(password)
    # ENCAPSULAMIENTO: el hash es privado y solo se modifica mediante este método.
    def set_password(self, password):
        if not password or len(password) < 12:
            raise ValueError('La contraseña debe tener al menos 12 caracteres.')
        self._password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self._password_hash, password)
    def display_label(self): return self.username

@login_manager.user_loader
def load_user(user_id):
    try: return db.session.get(User, int(user_id))
    except (TypeError, ValueError): return None
