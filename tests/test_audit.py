from io import BytesIO
from flask import url_for
from config import ProductionConfig
import pytest

from app import PortfolioFlask, create_app
from app.extensions import db
from app.models import Experience, Skill, Technology, User


def test_login_rejects_external_and_scheme_relative_next(client, admin):
    for target in ('https://outside.example/path', '//outside.example/path', '/\\outside.example'):
        response = client.post(f'/auth/login?next={target}', data={
            'username': 'admin', 'password': 'una-clave-segura-123',
        })
        assert response.status_code == 302
        assert response.headers['Location'].endswith('/admin/')
        client.post('/auth/logout')


def test_login_accepts_internal_next_and_edit_logout_flow(client, app, admin):
    logged_in = client.post('/auth/login?next=/admin/profile', data={
        'username': 'admin', 'password': 'una-clave-segura-123',
    })
    assert logged_in.headers['Location'].endswith('/admin/profile')
    saved = client.post('/admin/modal/experiences', data={
        'company': 'Acme', 'position': 'Developer', 'start_date': '2024-01-01',
        'end_date': '', 'description': 'Portfolio edit flow', 'activities': '', 'sort_order': '0',
    })
    assert saved.status_code == 200 and saved.json['ok']
    assert 'Developer' in client.get('/').get_data(as_text=True)
    assert client.post('/auth/logout').status_code == 302
    assert client.get('/admin/').status_code == 302
    assert 'data-admin-modal-host' not in client.get('/').get_data(as_text=True)
    with app.app_context():
        assert Experience.query.count() == 1


def test_name_uniqueness_is_consistent_across_sqlite_and_mariadb(client, app, admin):
    client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})
    first_skill = client.post('/admin/skills/new', data={
        'name': 'Café', 'category': 'hard', 'level': '80', 'sort_order': '0',
    })
    assert first_skill.status_code == 302
    duplicate_skill = client.post('/admin/skills/new', data={
        'name': 'cafe', 'category': 'hard', 'level': '70', 'sort_order': '1',
    })
    assert duplicate_skill.status_code == 200
    assert 'sin distinguir acentos o mayúsculas' in duplicate_skill.get_data(as_text=True)

    for number, technology_name in enumerate(('Café', 'cafe'), start=1):
        response = client.post('/admin/projects/new', data={
            'name': f'Proyecto {number}', 'description': 'Descripción de prueba',
            'new_technology': technology_name, 'sort_order': str(number),
        })
        assert response.status_code == 302
    with app.app_context():
        assert Skill.query.count() == 1
        assert Technology.query.count() == 1


def test_admin_usernames_are_normalized_case_insensitively(app):
    with app.app_context():
        first = User(username='Admin', password='una-clave-segura-123')
        assert first.username == 'admin'
        db.session.add(first)
        duplicate = User(username='admin', password='otra-clave-segura-123')
        db.session.add(duplicate)
        try:
            db.session.flush()
        except Exception:
            db.session.rollback()
        else:
            raise AssertionError('case-only username duplicates must be rejected on SQLite too')


def test_production_flask_app_refuses_debug_mode():
    app = PortfolioFlask('production-config-test')
    app.config['DEPLOYMENT_ENV'] = 'production'
    try:
        app.debug = True
    except RuntimeError as error:
        assert 'prohibido' in str(error)
    else:
        raise AssertionError('production app must reject debug mode')


def test_production_config_requires_real_secret_database_https_and_no_debug(monkeypatch):
    monkeypatch.delenv('SECRET_KEY', raising=False)
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('MYSQL_ADDON_URI', raising=False)
    with pytest.raises(RuntimeError, match='SECRET_KEY'):
        ProductionConfig.validate()

    monkeypatch.setenv('SECRET_KEY', 'a' * 48)
    with pytest.raises(RuntimeError, match='DATABASE_URL'):
        ProductionConfig.validate()

    monkeypatch.setenv('DATABASE_URL', 'mysql+pymysql://user:password@db/portfolio')
    monkeypatch.setenv('SESSION_COOKIE_SECURE', 'false')
    with pytest.raises(RuntimeError, match='SESSION_COOKIE_SECURE'):
        ProductionConfig.validate()

    monkeypatch.setenv('SESSION_COOKIE_SECURE', 'true')
    monkeypatch.setenv('FLASK_DEBUG', '1')
    with pytest.raises(RuntimeError, match='FLASK_DEBUG'):
        ProductionConfig.validate()

    monkeypatch.delenv('FLASK_DEBUG')
    ProductionConfig.validate()


def test_every_admin_post_requires_csrf_when_csrf_is_enabled():
    app = create_app('testing', {
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:', 'WTF_CSRF_ENABLED': True,
    })
    with app.app_context():
        db.create_all()
        user = User(username='admin', password='una-clave-segura-123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    client = app.test_client()
    with client.session_transaction() as session:
        session['_user_id'] = str(user_id)
        session['_fresh'] = True
    with app.test_request_context():
        post_rules = [rule for rule in app.url_map.iter_rules()
                      if rule.endpoint.startswith('admin.') and 'POST' in rule.methods]
        assert post_rules
        for rule in post_rules:
            values = {argument: {'resource': 'skills', 'record_id': 999}.get(argument, 'skills')
                      for argument in rule.arguments}
            path = url_for(rule.endpoint, **values)
            response = client.post(path, data={})
            assert response.status_code == 400, f'{rule.endpoint} accepted POST without CSRF'
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_branded_404_500_and_upload_limit_pages(app, client, admin):
    @app.get('/_test/server-error')
    def force_server_error():
        raise RuntimeError('hidden implementation detail')

    missing = client.get('/this-route-does-not-exist')
    assert missing.status_code == 404 and 'ERROR 404' in missing.get_data(as_text=True)

    app.config['PROPAGATE_EXCEPTIONS'] = False
    server_error = client.get('/_test/server-error')
    assert server_error.status_code == 500
    assert 'ERROR 500' in server_error.get_data(as_text=True)
    assert 'hidden implementation detail' not in server_error.get_data(as_text=True)

    client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})
    app.config['MAX_CONTENT_LENGTH'] = 256
    response = client.post('/admin/profile', data={
        'full_name': 'Test', 'photo': (BytesIO(b'x' * 1024), 'photo.png'),
    }, content_type='multipart/form-data')
    assert response.status_code == 413
    assert 'ERROR 413' in response.get_data(as_text=True)


def test_missing_admin_record_uses_friendly_404(client, admin):
    client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})
    for path in ('/admin/experiences/edit/999999', '/admin/modal/projects/999999/delete'):
        response = client.get(path)
        assert response.status_code == 404
        assert 'ERROR 404' in response.get_data(as_text=True)


def test_check_db_command_reports_configured_database_state(app):
    result = app.test_cli_runner().invoke(args=['check-db'])
    assert 'Conexión: sqlite' in result.output
    assert 'Motor InnoDB: No aplica' in result.output
    assert 'Migración Alembic:' in result.output
