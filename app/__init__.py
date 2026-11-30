"""Flask application factory and extension wiring."""
import os
from flask import Flask
from config import config_by_name
from .extensions import db, migrate, login_manager, csrf


class PortfolioFlask(Flask):
    """Prevent Flask CLI or app.run(debug=True) from enabling the debugger in production."""
    @Flask.debug.setter
    def debug(self, value):
        if value and self.config.get('DEPLOYMENT_ENV') == 'production':
            raise RuntimeError('El modo debug está prohibido con FLASK_CONFIG=production.')
        Flask.debug.fset(self, value)


def create_app(config_name=None, test_config=None):
    app = PortfolioFlask(__name__, instance_relative_config=True)
    selected_config = config_name or __import__('os').getenv('FLASK_CONFIG', 'development')
    config_class = config_by_name.get(selected_config)
    if config_class is None:
        raise ValueError(f'Configuración desconocida: {selected_config}')
    app.config.from_object(config_class)
    app.config['DEPLOYMENT_ENV'] = selected_config
    if selected_config == 'production':
        config_class.validate()
    if test_config:
        app.config.update(test_config)
    if selected_config == 'production':
        app.config['DEBUG'] = False
    # Keep each process's MySQL connections bounded for small managed database plans.
    if app.config['SQLALCHEMY_DATABASE_URI'].startswith(('mysql://', 'mysql+')):
        app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
            'pool_size': int(os.getenv('DB_POOL_SIZE', '1')),
            'max_overflow': int(os.getenv('DB_MAX_OVERFLOW', '0')),
            'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', '1800')),
            'pool_pre_ping': True,
        }
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    @app.after_request
    def add_content_type_protection(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        return response
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Iniciá sesión para acceder al área administrativa.'
    login_manager.login_message_category = 'warning'
    from . import models  # noqa: F401; registers model metadata
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.public import public_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    from .errors import register_error_handlers
    register_error_handlers(app)
    from .cli import register_cli
    register_cli(app)
    return app
