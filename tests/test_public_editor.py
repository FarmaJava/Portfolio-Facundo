from datetime import date

from app import create_app
from app.extensions import db
from app.models import Experience, User


def login(client):
    return client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})


def experience_data(**changes):
    data = {
        'company': 'Acme', 'position': 'Desarrolladora', 'start_date': '2024-01-01',
        'end_date': '', 'description': 'Trabajo en equipo', 'activities': 'Desarrollo',
        'sort_order': '0',
    }
    data.update(changes)
    return data


def test_public_editor_markup_is_only_rendered_for_authenticated_user(client, admin):
    anonymous = client.get('/').get_data(as_text=True)
    assert 'data-modal-url' not in anonymous
    assert 'data-admin-modal-host' not in anonymous
    assert 'editor-modal.js' not in anonymous

    login(client)
    authenticated = client.get('/').get_data(as_text=True)
    assert 'data-modal-url' in authenticated
    assert 'data-admin-modal-host' in authenticated
    assert 'editor-modal.js' in authenticated
    assert 'Modo edición' in authenticated
    assert 'Logout' in authenticated


def test_experience_modal_create_edit_invalid_delete_and_public_reflection(client, app, admin):
    login(client)
    create_fragment = client.get('/admin/modal/experiences')
    assert create_fragment.status_code == 200
    assert 'data-modal-form' in create_fragment.get_data(as_text=True)

    invalid = client.post('/admin/modal/experiences', data=experience_data(
        start_date='2025-05-01', end_date='2025-04-01'))
    assert invalid.status_code == 422
    assert 'no puede ser anterior' in invalid.get_data(as_text=True)
    with app.app_context():
        assert Experience.query.count() == 0

    saved = client.post('/admin/modal/experiences', data=experience_data())
    assert saved.status_code == 200 and saved.json['ok'] is True
    with app.app_context():
        item = Experience.query.one()
        item_id = item.id

    edit_url = f'/admin/modal/experiences/{item_id}?focus=position'
    assert client.get(edit_url).status_code == 200
    updated = client.post(edit_url, data=experience_data(position='Líder técnica'))
    assert updated.status_code == 200 and updated.json['ok'] is True
    assert 'Líder técnica' in client.get('/').get_data(as_text=True)

    confirm = client.get(f'/admin/modal/experiences/{item_id}/delete')
    assert confirm.status_code == 200
    assert 'Esta acción no se puede deshacer' in confirm.get_data(as_text=True)
    deleted = client.post(f'/admin/modal/experiences/{item_id}/delete', data={'submit': 'Eliminar'})
    assert deleted.status_code == 200 and deleted.json['ok'] is True
    with app.app_context():
        assert Experience.query.count() == 0


def test_public_editor_modal_routes_require_authentication(client):
    paths = ['/admin/modal/experiences', '/admin/modal/experiences/123',
             '/admin/modal/experiences/123/delete']
    for path in paths:
        response = client.get(path)
        assert response.status_code == 302
        assert '/auth/login' in response.headers['Location']


def test_public_editor_post_rejects_missing_csrf_token():
    app = create_app('testing', {
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:', 'WTF_CSRF_ENABLED': True,
    })
    with app.app_context():
        db.create_all()
        user = User(username='admin', password='una-clave-segura-123')
        db.session.add(user)
        item = Experience(company='Acme', position='Dev', start_date=date(2024, 1, 1))
        db.session.add(item)
        db.session.commit()
        user_id = user.id
        item_id = item.id
    client = app.test_client()
    with client.session_transaction() as session:
        session['_user_id'] = str(user_id)
        session['_fresh'] = True
    response = client.post('/admin/modal/experiences', data=experience_data())
    assert response.status_code == 400
    delete_response = client.post(f'/admin/modal/experiences/{item_id}/delete', data={'submit': 'Eliminar'})
    assert delete_response.status_code == 400
    with app.app_context():
        db.session.remove()
        db.drop_all()
