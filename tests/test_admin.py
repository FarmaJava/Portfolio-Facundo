from io import BytesIO
from flask import url_for
from pypdf import PdfWriter
from PIL import Image
from app import create_app
from app.extensions import db
from app.models import User, Profile, Experience, Education, Skill, Project, Technology, SocialLink, ProjectTechnology

def login(client):
    return client.post('/auth/login', data={'username': 'admin', 'password': 'una-clave-segura-123'})

def png_bytes(color='blue'):
    stream=BytesIO(); Image.new('RGB',(8,8),color=color).save(stream,format='PNG'); stream.seek(0); return stream

def pdf_bytes():
    writer=PdfWriter(); writer.add_blank_page(width=72,height=72); stream=BytesIO(); writer.write(stream); stream.seek(0); return stream

def test_every_admin_blueprint_route_redirects_without_session(app,client):
    with app.test_request_context():
        rules=[rule for rule in app.url_map.iter_rules() if rule.endpoint.startswith('admin.')]
        assert rules
        for rule in rules:
            values={arg:{'resource':'skills','record_id':999}.get(arg,'skills') for arg in rule.arguments}
            path=url_for(rule.endpoint,**values); method='GET' if 'GET' in rule.methods else 'POST'
            response=client.open(path,method=method)
            assert response.status_code==302, f'{rule.endpoint} ({method}) was not protected'
            assert '/auth/login' in response.headers['Location']

def test_profile_crud_files_replacement_and_public_reflection(app,client,admin,tmp_path):
    login(client); app.config['UPLOAD_FOLDER']=str(tmp_path/'uploads')
    data={'full_name':'Ada Portfolio','headline':'Desarrolladora','introduction':'Presentación','about':'Texto biográfico',
          'location':'Córdoba, Argentina','photo':(png_bytes(),'portrait.png'),'banner':(png_bytes('green'),'banner.png'),
          'cv':(pdf_bytes(),'resume.pdf')}
    assert client.post('/admin/profile',data=data,content_type='multipart/form-data').status_code==302
    with app.app_context():
        profile=Profile.get_primary(); old=[profile.photo_filename,profile.banner_filename,profile.cv_filename]
        assert all((tmp_path/'uploads'/name).is_file() for name in old)
    body=client.get('/').get_data(as_text=True)
    assert 'Ada Portfolio' in body and 'maps?q=C%C3%B3rdoba' in body and 'Descargar CV' in body
    assert client.get('/cv').status_code==200
    data={'full_name':'Ada Portfolio','headline':'Desarrolladora','introduction':'Presentación','about':'Texto biográfico',
          'location':'Córdoba, Argentina','photo':(png_bytes('red'),'portrait-new.png')}
    assert client.post('/admin/profile',data=data,content_type='multipart/form-data').status_code==302
    with app.app_context():
        profile=Profile.get_primary(); assert profile.photo_filename!=old[0]
        assert profile.banner_filename==old[1] and profile.cv_filename==old[2]
        assert not (tmp_path/'uploads'/old[0]).exists()
    assert client.post('/admin/profile',data={'full_name':'Ada Portfolio','remove_cv':'y'}).status_code==302
    assert client.get('/cv').status_code==404 and not (tmp_path/'uploads'/old[2]).exists()

def test_experience_crud_and_date_validation(client,app,admin):
    login(client)
    invalid=client.post('/admin/experiences/new',data={'company':'Acme','position':'Dev','start_date':'2025-05-01','end_date':'2025-04-01'})
    assert invalid.status_code==200 and 'no puede ser anterior' in invalid.get_data(as_text=True)
    with app.app_context(): assert Experience.query.count()==0
    data={'company':'Acme','position':'Dev','start_date':'2024-01-01','end_date':'','description':'Trabajo','activities':'Tareas','sort_order':'1'}
    assert client.post('/admin/experiences/new',data=data).status_code==302
    with app.app_context(): record_id=Experience.query.one().id
    assert client.get('/admin/experiences').status_code==200
    data['position']='Senior Dev'; data['description']='Actualizado'
    assert client.post(f'/admin/experiences/edit/{record_id}',data=data).status_code==302
    assert 'Senior Dev' in client.get('/').get_data(as_text=True)
    assert client.post(f'/admin/experiences/delete/{record_id}').status_code==302
    with app.app_context(): assert Experience.query.count()==0

def test_education_crud(client,app,admin):
    login(client)
    data={'institution':'Instituto','qualification':'Técnico','description':'Carrera','start_date':'2023-03-01','end_date':'','status':'in_progress','sort_order':'0'}
    assert client.post('/admin/education/new',data=data).status_code==302
    with app.app_context(): item=Education.query.one(); item_id=item.id
    assert client.get('/admin/education').status_code==200
    data['status']='completed'; data['end_date']='2025-12-01'
    assert client.post(f'/admin/education/edit/{item_id}',data=data).status_code==302
    assert 'Finalizado' in client.get('/').get_data(as_text=True)
    assert client.post(f'/admin/education/delete/{item_id}').status_code==302
    with app.app_context(): assert Education.query.count()==0

def test_skill_crud_grouping_and_validation(client,app,admin):
    login(client)
    invalid=client.post('/admin/skills/new',data={'name':'SQL','category':'hard','group_name':'Datos','level':'101'})
    assert invalid.status_code==200 and 'Number must be between 0 and 100' in invalid.get_data(as_text=True)
    with app.app_context(): assert Skill.query.count()==0
    data={'name':'SQL','category':'hard','group_name':'Bases de datos','level':'85','sort_order':'3'}
    assert client.post('/admin/skills/new',data=data).status_code==302
    with app.app_context(): item=Skill.query.one(); item_id=item.id
    assert client.get('/admin/skills').status_code==200
    assert 'Bases de datos' in client.get('/').get_data(as_text=True)
    data['group_name']='Datos'; data['level']='90'
    assert client.post(f'/admin/skills/edit/{item_id}',data=data).status_code==302
    assert client.post(f'/admin/skills/delete/{item_id}').status_code==302
    with app.app_context(): assert Skill.query.count()==0

def test_project_crud_many_to_many_and_technology_protection(client,app,admin,tmp_path):
    login(client); app.config['UPLOAD_FOLDER']=str(tmp_path/'uploads')
    with app.app_context():
        db.session.add(Technology(name='Python',slug='python')); db.session.commit(); py_id=Technology.query.one().id
    data={'name':'Portfolio','description':'Proyecto profesional','completed_on':'2025-01-01','repository_url':'https://github.com/example/portfolio',
          'demo_url':'','sort_order':'1','technology_ids':[str(py_id)],'new_technology':'Flask',
          'image':(png_bytes(),'cover.png')}
    assert client.post('/admin/projects/new',data=data,content_type='multipart/form-data').status_code==302
    with app.app_context():
        project=Project.query.one(); project_id=project.id
        assert {t.name for t in project.technologies}=={'Python','Flask'}
        image_filename=project.image_filename
        assert (tmp_path/'uploads'/image_filename).is_file()
        flask_id=Technology.query.filter_by(name='Flask').one().id
    assert client.get('/admin/projects').status_code==200
    assert client.get('/admin/technologies').status_code==200
    assert 'Portfolio' in client.get('/').get_data(as_text=True)
    response=client.post(f'/admin/technologies/delete/{flask_id}',follow_redirects=True)
    assert 'asociada a 1 proyecto' in response.get_data(as_text=True)
    with app.app_context(): assert db.session.get(Technology,flask_id) is not None
    edit={'name':'Portfolio actualizado','description':'Nueva descripción','completed_on':'','repository_url':'javascript:alert(1)',
          'demo_url':'','sort_order':'0','technology_ids':[str(py_id)],'new_technology':''}
    bad=client.post(f'/admin/projects/edit/{project_id}',data=edit)
    assert bad.status_code==200 and 'URL http/https válida' in bad.get_data(as_text=True)
    edit['repository_url']='https://github.com/example/portfolio'
    assert client.post(f'/admin/projects/edit/{project_id}',data=edit).status_code==302
    with app.app_context():
        project=db.session.get(Project,project_id); assert project.name=='Portfolio actualizado'
        assert [t.name for t in project.technologies]==['Python']
        assert db.session.query(ProjectTechnology).count()==1
    assert client.post(f'/admin/projects/delete/{project_id}').status_code==302
    assert not (tmp_path/'uploads'/image_filename).exists()
    with app.app_context():
        assert Project.query.count()==0 and db.session.query(ProjectTechnology).count()==0
        assert Technology.query.count()==2
    assert client.post(f'/admin/technologies/delete/{flask_id}').status_code==302
    with app.app_context(): assert Technology.query.count()==1

def test_social_links_crud_and_mailto_validation(client,app,admin):
    login(client)
    bad=client.post('/admin/social-links/new',data={'label':'Email','url':'javascript:alert(1)','icon':'','sort_order':'0'})
    assert bad.status_code==200 and 'http/https o un enlace mailto' in bad.get_data(as_text=True)
    data={'label':'Email','url':'mailto:hello@example.com','icon':'fa-solid fa-envelope','sort_order':'0'}
    assert client.post('/admin/social-links/new',data=data).status_code==302
    with app.app_context(): item=SocialLink.query.one(); item_id=item.id
    assert client.get('/admin/social-links').status_code==200
    assert 'mailto:hello@example.com' in client.get('/').get_data(as_text=True)
    data.update(label='Correo',url='https://example.com')
    assert client.post(f'/admin/social-links/edit/{item_id}',data=data).status_code==302
    assert client.post(f'/admin/social-links/delete/{item_id}').status_code==302
    with app.app_context(): assert SocialLink.query.count()==0

def test_admin_rejects_post_without_csrf_token(app):
    csrf_app=create_app('testing',{'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:','WTF_CSRF_ENABLED':True})
    with csrf_app.app_context():
        db.create_all(); user=User(username='admin',password='una-clave-segura-123'); db.session.add(user); db.session.commit(); user_id=user.id
    client=csrf_app.test_client()
    with client.session_transaction() as session: session['_user_id']=str(user_id); session['_fresh']=True
    response=client.post('/admin/skills/new',data={'name':'Python','category':'hard','level':'80'})
    assert response.status_code==400
    with csrf_app.app_context(): db.session.remove(); db.drop_all()


def test_admin_dashboard_lists_and_forms_render(client,admin):
    login(client)
    paths=['/admin/','/admin/profile','/admin/experiences','/admin/experiences/new',
           '/admin/education','/admin/education/new','/admin/skills','/admin/skills/new',
           '/admin/projects','/admin/projects/new','/admin/social-links','/admin/social-links/new',
           '/admin/technologies']
    for path in paths:
        response=client.get(path)
        assert response.status_code==200, f'{path} did not render'
        assert 'admin.css' in response.get_data(as_text=True)


def test_invalid_image_upload_is_reported_and_not_saved(client,app,admin,tmp_path):
    login(client); app.config['UPLOAD_FOLDER']=str(tmp_path/'uploads')
    response=client.post('/admin/profile',data={'full_name':'Invalid upload','photo':(BytesIO(b'MZ executable'),'not-image.png')},content_type='multipart/form-data')
    assert response.status_code==200 and 'La imagen no es válida' in response.get_data(as_text=True)
    with app.app_context(): assert Profile.get_primary() is None
    assert not (tmp_path/'uploads').exists()
