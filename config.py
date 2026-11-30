"""Environment based configuration; no secrets are committed."""
import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent

def database_url():
    # Clever Cloud / managed MySQL providers commonly expose MYSQL_ADDON_URI.
    value = os.getenv('DATABASE_URL') or os.getenv('MYSQL_ADDON_URI')
    if value and value.startswith('mysql://'):
        value = value.replace('mysql://', 'mysql+pymysql://', 1)
    return value or 'mysql+pymysql://root@127.0.0.1:3306/portfolio?charset=utf8mb4'

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 9 * 1024 * 1024))
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', str(BASE_DIR / 'instance' / 'uploads'))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'false').lower() in {'1', 'true', 'yes'}
    REMEMBER_COOKIE_HTTPONLY = True
    WTF_CSRF_TIME_LIMIT = 3600

class DevelopmentConfig(Config):
    DEBUG = True
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-change-me')
class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'true').lower() in {'1', 'true', 'yes'}
    REMEMBER_COOKIE_SECURE = True
    @classmethod
    def validate(cls):
        secret_key = os.getenv('SECRET_KEY', '')
        if len(secret_key) < 32 or secret_key == 'dev-only-change-me':
            raise RuntimeError('Definí SECRET_KEY aleatoria de al menos 32 caracteres en producción.')
        if not (os.getenv('DATABASE_URL') or os.getenv('MYSQL_ADDON_URI')):
            raise RuntimeError('Definí DATABASE_URL o MYSQL_ADDON_URI en producción.')
        secure_cookie = os.getenv('SESSION_COOKIE_SECURE', 'true').lower() in {'1', 'true', 'yes'}
        if not secure_cookie:
            raise RuntimeError('SESSION_COOKIE_SECURE debe estar activo en producción con HTTPS.')
        if os.getenv('FLASK_DEBUG', '').lower() in {'1', 'true', 'yes'}:
            raise RuntimeError('FLASK_DEBUG no puede estar activo en producción.')
class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = 'test-only-secret-key'
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
config_by_name = {'development': DevelopmentConfig, 'production': ProductionConfig, 'testing': TestingConfig}
