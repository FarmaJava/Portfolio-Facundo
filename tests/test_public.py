from datetime import date
from app.extensions import db
from app.models import Profile, Project, Technology, SocialLink
from app.services.portfolio_page import safe_http_url


def test_public_page_renders_empty_database(client):
    response = client.get('/')
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'Este espacio se completará con mi experiencia laboral.' in body
    assert 'Formación por agregar' in body
    assert 'Proyectos en camino' in body
    assert 'El mapa aparecerá cuando se configure una ubicación.' in body
    assert 'maps?q=' not in body
    assert 'Descargar CV' not in body
    assert 'name="csrf_token"' not in body


def test_public_routes_and_assets(client):
    assert client.get('/health').status_code == 200
    assert client.get('/api/profile').status_code == 200
    assert client.get('/cv').status_code == 404
    assert client.get('/uploads/cv/secret.pdf').status_code == 404
    assert client.get('/static/favicon/favicon.svg').status_code == 200
    assert client.get('/static/css/portfolio.css').status_code == 200


def test_demo_seed_renders_all_sections_and_clear_removes_tagged_rows(app, client):
    runner = app.test_cli_runner()
    seeded = runner.invoke(args=['seed-demo'])
    assert seeded.exit_code == 0, seeded.output
    body = client.get('/').get_data(as_text=True)
    assert '[PROVISIONAL] Perfil de demostración' in body
    assert '[PROVISIONAL] Formación técnica' in body
    assert '[PROVISIONAL] Proyecto de muestra' in body
    assert '[PROVISIONAL] Python' in body
    assert 'maps?q=' in body
    assert client.get('/health').status_code == 200
    profile_response = client.get('/api/profile')
    assert profile_response.status_code == 200
    assert profile_response.json['profile']['full_name'] == '[PROVISIONAL] Perfil de demostración'
    assert client.get('/cv').status_code == 404
    assert client.get('/uploads/profile/missing.png').status_code == 404
    assert client.get('/static/favicon/favicon.svg').status_code == 200
    cleared = runner.invoke(args=['clear-demo'])
    assert cleared.exit_code == 0, cleared.output
    with app.app_context():
        assert Project.query.count() == 0
        assert Technology.query.count() == 0
        assert SocialLink.query.count() == 0
        assert Profile.get_primary().full_name == ''
    body_after = client.get('/').get_data(as_text=True)
    assert '[PROVISIONAL]' not in body_after
    assert 'maps?q=' not in body_after


def test_demo_refuses_to_overwrite_real_profile(app):
    with app.app_context():
        profile = Profile.get_or_create()
        profile.full_name = 'Nombre real'
        db.session.commit()
    result = app.test_cli_runner().invoke(args=['seed-demo'])
    assert result.exit_code != 0
    assert 'no lo sobrescribe' in result.output
    with app.app_context(): assert Profile.get_primary().full_name == 'Nombre real'


def test_external_url_filter_allows_only_http_schemes():
    assert safe_http_url('https://github.com/example') == 'https://github.com/example'
    assert safe_http_url('http://example.com') == 'http://example.com'
    assert safe_http_url('javascript:alert(1)') is None
    assert safe_http_url('//example.com/path') is None
    assert safe_http_url('https://example.com\\evil') is None


def test_untrusted_external_urls_are_not_rendered(client, app):
    with app.app_context():
        project = Project(name='Proyecto', description='<script>alert(1)</script>', repository_url='javascript:alert(1)')
        link = SocialLink(label='Malicioso', url='javascript:alert(2)')
        db.session.add_all([project, link])
        db.session.commit()
    body = client.get('/').get_data(as_text=True)
    assert 'href="javascript:' not in body
    assert '<script>alert(1)</script>' not in body
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in body


def test_admin_buttons_are_absent_for_visitors_and_auth_button_changes(client, admin):
    response = client.get('/')
    assert 'Login' in response.get_data(as_text=True)
    assert 'data-admin-modal-host' not in response.get_data(as_text=True)
    client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})
    body = client.get('/').get_data(as_text=True)
    assert 'Logout' in body
    assert 'data-admin-modal-host' in body


def test_cv_download_and_safe_uploaded_images(app, client, tmp_path):
    from pathlib import Path
    from PIL import Image
    import io
    upload_root = tmp_path / 'uploads'
    (upload_root / 'cv').mkdir(parents=True)
    (upload_root / 'profile').mkdir(parents=True)
    (upload_root / 'cv' / 'resume.pdf').write_bytes(b'%PDF-1.4\nexample')
    image_bytes = io.BytesIO()
    Image.new('RGB', (2, 2), color='purple').save(image_bytes, format='PNG')
    (upload_root / 'profile' / 'avatar.png').write_bytes(image_bytes.getvalue())
    app.config['UPLOAD_FOLDER'] = str(upload_root)
    with app.app_context():
        profile = Profile.get_or_create()
        profile.cv_filename = 'cv/resume.pdf'
        profile.photo_filename = 'profile/avatar.png'
        db.session.commit()
    cv = client.get('/cv')
    assert cv.status_code == 200
    assert cv.headers.get('Content-Disposition', '').startswith('attachment;')
    assert client.get('/uploads/profile/avatar.png').status_code == 200
    assert client.get('/uploads/cv/resume.pdf').status_code == 404
    assert client.get('/uploads/profile/../../cv/resume.pdf').status_code == 404
