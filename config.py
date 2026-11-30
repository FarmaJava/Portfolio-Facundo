"""Environment based configuration; no secrets are committed."""
import os
from pathlib import Path
from sqlalchemy.engine import URL, make_url
BASE_DIR = Path(__file__).resolve().parent

def database_url():
    """Normalize MySQL URLs and accept Clever Cloud's individual add-on values."""
    value = os.getenv('DATABASE_URL') or os.getenv('MYSQL_ADDON_URI')
    if value:
        parsed = make_url(value)
        if parsed.drivername in {'mysql', 'mysql+pymysql'}:
            query = dict(parsed.query)
            query.setdefault('charset', 'utf8mb4')
            parsed = parsed.set(drivername='mysql+pymysql', query=query)
        return parsed.render_as_string(hide_password=False)

    # Clever Cloud currently exposes these individual variables for MySQL.
    host = os.getenv('MYSQL_ADDON_HOST')
    username = os.getenv('MYSQL_ADDON_USER')
    password = os.getenv('MYSQL_ADDON_PASSWORD')
    database = os.getenv('MYSQL_ADDON_DB')
    if all((host, username, password, database)):
        return URL.create(
            'mysql+pymysql',
            username=username,
            password=password,
            host=host,
            port=int(os.getenv('MYSQL_ADDON_PORT') or 3306),
            database=database,
            query={'charset': 'utf8mb4'},
        ).render_as_string(hide_password=False)
    return value or 'mysql+pymysql://root@127.0.0.1:3306/portfolio?charset=utf8mb4'

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # One connection per Gunicorn worker; pool size is set by create_app for MySQL only.
    SQLALCHEMY_ENGINE_OPTIONS = {}
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 9 * 1024 * 1024))
    _upload_folder = Path(os.getenv('UPLOAD_FOLDER', str(BASE_DIR / 'instance' / 'uploads')))
    UPLOAD_FOLDER = str(_upload_folder if _upload_folder.is_absolute() else BASE_DIR / _upload_folder)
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
            if not all(os.getenv(key) for key in ('MYSQL_ADDON_HOST', 'MYSQL_ADDON_USER',
                                                   'MYSQL_ADDON_PASSWORD', 'MYSQL_ADDON_DB')):
                raise RuntimeError('Definí DATABASE_URL, MYSQL_ADDON_URI o las variables MYSQL_ADDON_* en producción.')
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
