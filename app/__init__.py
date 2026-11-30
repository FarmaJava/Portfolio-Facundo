"""Flask application factory and extension wiring."""
from flask import Flask
from config import config_by_name
from .extensions import db, migrate, login_manager, csrf

def create_app(config_name=None, test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    selected_config = config_name or __import__('os').getenv('FLASK_CONFIG', 'development')
    config_class = config_by_name.get(selected_config, config_by_name['development'])
    app.config.from_object(config_class)
    if selected_config == 'production':
        config_class.validate()
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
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
    from .cli import register_cli
    register_cli(app)
    return app
