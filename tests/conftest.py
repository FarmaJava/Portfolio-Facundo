import pytest
from app import create_app
from app.extensions import db
from app.models import User

@pytest.fixture
def app():
    application = create_app('testing', {'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:', 'WTF_CSRF_ENABLED': False})
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def admin(app):
    with app.app_context():
        user = User(username='admin', password='una-clave-segura-123')
        db.session.add(user); db.session.commit()
        return user.id
