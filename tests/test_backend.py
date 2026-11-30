from app.extensions import db
from app.models import User, Profile, Project, Technology
from app.forms import LoginForm

def test_models_and_many_to_many(app):
    with app.app_context():
        db.session.add_all([Profile(), Project(name='Demo', description='Descripción'), Technology(name='Python', slug='python')])
        db.session.commit()
        project = Project.query.one(); project.technologies.append(Technology.query.one()); db.session.commit()
        assert project.technologies[0].name == 'Python'
        assert len(db.metadata.tables) >= 9

def test_database_connection(app):
    with app.app_context(): assert db.session.execute(db.text('SELECT 1')).scalar_one() == 1

def test_password_hash_and_verification(app):
    with app.app_context():
        user = User(username='admin', password='una-clave-segura-123')
        assert user._password_hash != 'una-clave-segura-123'
        assert user.check_password('una-clave-segura-123')
        assert not user.check_password('incorrecta')

def test_login_success_and_failure(client, admin):
    ok = client.post('/auth/login', data={'username':'admin','password':'una-clave-segura-123'})
    assert ok.status_code == 302 and '/admin' in ok.headers['Location']
    client.post('/auth/logout')
    bad = client.post('/auth/login', data={'username':'admin','password':'incorrecta'})
    assert bad.status_code == 200
    assert 'incorrectos' in bad.get_data(as_text=True)

def test_admin_route_requires_authentication(client, admin):
    response = client.get('/admin/')
    assert response.status_code == 302 and '/auth/login' in response.headers['Location']
    client.post('/auth/login', data={'username':'admin','password':'una-clave-segura-123'})
    assert client.get('/admin/').status_code == 200

def test_form_validates_required_fields(app):
    with app.test_request_context('/', method='POST', data={'username':'','password':''}):
        form = LoginForm()
        assert not form.validate()
        assert form.username.errors and form.password.errors

def test_rejects_short_admin_password(app):
    with app.app_context():
        try: User(username='admin', password='short')
        except ValueError: pass
        else: assert False, 'short password should fail'


def test_profile_get_or_create_returns_single_record(app):
    with app.app_context():
        first = Profile.get_or_create()
        second = Profile.get_or_create()
        db.session.commit()
        assert first.id == second.id == 1
        assert Profile.query.count() == 1

def test_profile_has_no_auto_increment_check_constraint(app):
    checks = [constraint.name for constraint in Profile.__table__.constraints if isinstance(constraint, db.CheckConstraint)]
    assert 'ck_single_profile_row' not in checks


def test_enum_values_are_validated_in_application(app):
    from sqlalchemy.exc import StatementError
    from app.models import Education, Skill
    from datetime import date
    with app.app_context():
        db.session.add(Skill(name='Invalid category', category='other', level=50))
        try:
            db.session.flush()
        except StatementError:
            db.session.rollback()
        else:
            assert False, 'invalid enum should be rejected before database-specific enum behavior'
        db.session.add(Education(institution='Inst', qualification='Title', start_date=date(2024, 1, 1), status='unknown'))
        try:
            db.session.flush()
        except StatementError:
            db.session.rollback()
        else:
            assert False, 'invalid education status should be rejected'
