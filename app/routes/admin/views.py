"""Protected administrator dashboard and reusable resource CRUD routes."""
from flask import abort, flash, jsonify, redirect, render_template, request, url_for
from sqlalchemy import asc
from wtforms import SelectChoice
from ...extensions import db
from ...forms import (AdminProfileForm, ExperienceForm, EducationForm, SkillForm,
                      ProjectForm, SocialLinkForm, TechnologyForm, DeleteForm)
from ...models import Profile, Experience, Education, Skill, Project, Technology, SocialLink
from ...services.admin_crud import (ResourceSpec, ModelCrudService, ProfileCrudService,
                                    ProjectCrudService, TechnologyCrudService, SkillCrudService,
                                    AdminOperationError)
from ..admin import admin_bp

RESOURCE_SPECS = {
    'experiences': ResourceSpec(Experience, ExperienceForm,
        ('company', 'position', 'start_date', 'end_date', 'description', 'activities', 'sort_order'),
        (('position', 'Cargo'), ('company', 'Empresa'), ('start_date', 'Inicio'), ('end_date', 'Fin')), {},
        (asc(Experience.sort_order), Experience.start_date.desc())),
    'education': ResourceSpec(Education, EducationForm,
        ('institution', 'qualification', 'description', 'start_date', 'end_date', 'status', 'sort_order'),
        (('qualification', 'Formación'), ('institution', 'Institución'), ('status', 'Estado'), ('start_date', 'Inicio')),
        {'institution_logo': {'column': 'institution_logo_filename', 'purpose': 'education', 'remove': 'remove_institution_logo'}},
        (asc(Education.sort_order), Education.start_date.desc())),
    'skills': ResourceSpec(Skill, SkillForm,
        ('name', 'category', 'group_name', 'level', 'sort_order'),
        (('name', 'Habilidad'), ('category', 'Categoría'), ('group_name', 'Grupo'), ('level', 'Nivel'), ('sort_order', 'Orden')), {},
        (asc(Skill.sort_order), asc(Skill.category), asc(Skill.group_name), asc(Skill.name))),
    'projects': ResourceSpec(Project, ProjectForm,
        ('name', 'description', 'completed_on', 'repository_url', 'demo_url', 'sort_order'),
        (('name', 'Proyecto'), ('completed_on', 'Fecha'), ('technologies', 'Tecnologías'), ('sort_order', 'Orden')),
        {'image': {'column': 'image_filename', 'purpose': 'project', 'remove': 'remove_image'}},
        (asc(Project.sort_order), Project.id.desc())),
    'social-links': ResourceSpec(SocialLink, SocialLinkForm,
        ('label', 'url', 'icon', 'sort_order'),
        (('label', 'Medio'), ('url', 'URL'), ('icon', 'Icono'), ('sort_order', 'Orden')), {},
        (asc(SocialLink.sort_order), asc(SocialLink.id))),
    'technologies': ResourceSpec(Technology, TechnologyForm,
        ('name',), (('name', 'Tecnología'), ('usage_count', 'Proyectos que la usan')), {}, (asc(Technology.name),)),
}

PROFILE_SPEC = ResourceSpec(Profile, AdminProfileForm,
    ('full_name', 'headline', 'introduction', 'about', 'location'),
    (), {
        'photo': {'column': 'photo_filename', 'purpose': 'profile', 'remove': 'remove_photo'},
        'banner': {'column': 'banner_filename', 'purpose': 'profile', 'remove': 'remove_banner'},
        'cv': {'column': 'cv_filename', 'purpose': 'cv', 'remove': 'remove_cv'},
    })


def get_service(resource):
    spec = RESOURCE_SPECS.get(resource)
    if spec is None: abort(404)
    if resource == 'technologies': return TechnologyCrudService(spec)
    if resource == 'projects': return ProjectCrudService(spec)
    if resource == 'skills': return SkillCrudService(spec)
    return ModelCrudService(spec)


def setup_form(service, form, record=None):
    if isinstance(form, ProjectForm):
        form.technology_ids.choices = [SelectChoice(str(item.id), item.name) for item in Technology.query.order_by(Technology.name).all()]
        if record is not None and not form.is_submitted():
            form.technology_ids.data = [item.id for item in record.technologies]
    return form


def existing_files(record, spec):
    files = {}
    for input_name, config in spec.files.items():
        filename = getattr(record, config['column'])
        if not filename: continue
        if config['purpose'] == 'cv':
            files[input_name] = {'name': filename, 'url': url_for('public.download_cv')}
        else:
            files[input_name] = {'name': filename, 'url': url_for('public.uploaded_file', filename=filename)}
    return files


@admin_bp.get('/')
def index():
    profile = Profile.get_primary()
    stats = {
        'projects': Project.query.count(), 'experiences': Experience.query.count(),
        'education': Education.query.count(), 'skills': Skill.query.count(),
        'contacts': SocialLink.query.count(),
        'cv': bool(profile and profile.cv_filename),
        'photo': bool(profile and profile.photo_filename),
        'banner': bool(profile and profile.banner_filename),
    }
    return render_template('admin/dashboard.html', stats=stats)


@admin_bp.route('/profile', methods=['GET', 'POST'])
def profile():
    service = ProfileCrudService(PROFILE_SPEC)
    record = service.get_record()
    form = AdminProfileForm(obj=record)
    if form.validate_on_submit():
        try:
            service.save(form, record)
            flash('Perfil actualizado correctamente.', 'success')
            return redirect(url_for('admin.profile'))
        except AdminOperationError as exc:
            flash(str(exc), 'error')
    return render_template('admin/form.html', title='Editar perfil', section='profile',
                           form=form, record=record, existing_files=existing_files(record, PROFILE_SPEC))


@admin_bp.get('/<resource>')
def list_resource(resource):
    if resource == 'profile': return redirect(url_for('admin.profile'))
    service = get_service(resource)
    return render_template('admin/list.html', resource=resource, title=_title(resource),
                           columns=service.spec.columns, records=service.list_records(), delete_form=DeleteForm())


@admin_bp.route('/<resource>/new', methods=['GET', 'POST'])
def create_resource(resource):
    service = get_service(resource)
    if resource == 'technologies':
        # Technologies are created through project editing to avoid orphan duplicates.
        flash('Agregá una tecnología desde el formulario de un proyecto.', 'info')
        return redirect(url_for('admin.list_resource', resource=resource))
    record = service.create_record()
    form = setup_form(service, service.spec.form_class(), record)
    if form.validate_on_submit():
        try:
            service.save(form, record)
            flash(f'{_singular_title(resource)} creado correctamente.', 'success')
            return redirect(url_for('admin.list_resource', resource=resource))
        except AdminOperationError as exc:
            flash(str(exc), 'error')
    return render_template('admin/form.html', title=f'Nuevo {_singular_title(resource)}',
                           section=resource, form=form, record=record, existing_files={})


@admin_bp.route('/<resource>/edit/<int:record_id>', methods=['GET', 'POST'])
def edit_resource(resource, record_id):
    service = get_service(resource)
    record = service.get_record(record_id)
    form = setup_form(service, service.spec.form_class(obj=record), record)
    if form.validate_on_submit():
        try:
            service.save(form, record)
            flash(f'{_singular_title(resource)} actualizado correctamente.', 'success')
            return redirect(url_for('admin.list_resource', resource=resource))
        except AdminOperationError as exc:
            flash(str(exc), 'error')
    return render_template('admin/form.html', title=f'Editar {_singular_title(resource)}',
                           section=resource, form=form, record=record,
                           existing_files=existing_files(record, service.spec))


@admin_bp.post('/<resource>/delete/<int:record_id>')
def delete_resource(resource, record_id):
    service = get_service(resource)
    record = service.get_record(record_id)
    try:
        service.delete(record)
        flash(f'{_singular_title(resource)} eliminado correctamente.', 'success')
    except AdminOperationError as exc:
        flash(str(exc), 'error')
    return redirect(url_for('admin.list_resource', resource=resource))


def _singular_title(resource):
    singular = {'experiences': 'Experiencia', 'education': 'Estudio', 'skills': 'Habilidad',
                'projects': 'Proyecto', 'social-links': 'Contacto'}
    return singular.get(resource, _title(resource))

def _title(resource):
    titles = {'experiences': 'Experiencias', 'education': 'Educación', 'skills': 'Habilidades',
              'projects': 'Proyectos', 'social-links': 'Redes y contactos', 'technologies': 'Tecnologías'}
    if resource not in titles: abort(404)
    return titles[resource]


@admin_bp.route('/modal/<resource>', methods=['GET', 'POST'])
@admin_bp.route('/modal/<resource>/<int:record_id>', methods=['GET', 'POST'])
def modal_form(resource, record_id=None):
    """Return the shared 4A form as a fragment, or save it through the same service."""
    if resource == 'profile':
        if record_id is not None: abort(404)
        service = ProfileCrudService(PROFILE_SPEC)
    else:
        if resource == 'technologies': abort(404)
        service = get_service(resource)
    record = service.get_record(record_id) if record_id is not None or resource == 'profile' else service.create_record()
    form = service.spec.form_class(obj=record)
    setup_form(service, form, record)
    focus = request.args.get('focus', '')
    if resource == 'skills' and record_id is None and request.method == 'GET':
        requested_category = request.args.get('category')
        if requested_category in {'hard', 'soft'}: form.category.data = requested_category
    action_url = request.path
    if request.args.get('focus'):
        action_url += '?focus=' + request.args['focus']
    if form.validate_on_submit():
        try:
            service.save(form, record)
            message = 'Perfil actualizado.' if resource == 'profile' else f'{_singular_title(resource)} guardado correctamente.'
            flash(message, 'success')
            return jsonify({'ok': True, 'message': message})
        except AdminOperationError as exc:
            return render_template('admin/modal_form.html', title=_modal_title(resource, record_id),
                                   section=resource, form=form, record=record, focus=focus,
                                   action_url=action_url, error_message=str(exc),
                                   existing_files=existing_files(record, service.spec)), 422
    if request.method == 'POST':
        return render_template('admin/modal_form.html', title=_modal_title(resource, record_id),
                               section=resource, form=form, record=record, focus=focus,
                               action_url=action_url, existing_files=existing_files(record, service.spec)), 422
    return render_template('admin/modal_form.html', title=_modal_title(resource, record_id),
                           section=resource, form=form, record=record, focus=focus,
                           action_url=action_url, existing_files=existing_files(record, service.spec))


@admin_bp.route('/modal/<resource>/<int:record_id>/delete', methods=['GET', 'POST'])
def modal_delete(resource, record_id):
    if resource == 'profile' or resource == 'technologies': abort(404)
    service = get_service(resource)
    record = service.get_record(record_id)
    form = DeleteForm()
    if form.validate_on_submit():
        try:
            service.delete(record)
            message = f'{_singular_title(resource)} eliminado correctamente.'
            flash(message, 'success')
            return jsonify({'ok': True, 'message': message})
        except AdminOperationError as exc:
            return render_template('admin/modal_delete.html', form=form, action_url=request.path,
                                   item_label=record.display_label(), error_message=str(exc)), 409
    return render_template('admin/modal_delete.html', form=form, action_url=request.path,
                           item_label=record.display_label())


def _modal_title(resource, record_id):
    if resource == 'profile': return 'Editar perfil'
    return f'{"Editar" if record_id is not None else "Agregar"} {_singular_title(resource).lower()}'
