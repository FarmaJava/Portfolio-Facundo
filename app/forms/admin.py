import re
from urllib.parse import urlsplit
from flask_wtf import FlaskForm
from wtforms import (StringField, TextAreaField, DateField, IntegerField, SelectField,
                     SelectMultipleField, FileField, BooleanField, SubmitField, SelectChoice)
from wtforms.validators import DataRequired, Optional, Length, NumberRange, ValidationError


def validate_dates(form, field):
    if field.data and form.start_date.data and field.data < form.start_date.data:
        raise ValidationError('La fecha de fin no puede ser anterior a la de inicio.')


def validate_http_url(form, field):
    value = (field.data or '').strip()
    if not value: return
    try:
        if any(character in value for character in "\\\r\n\t"): raise ValueError('invalid URL')
        parsed = urlsplit(value)
        if parsed.scheme.lower() in {'http', 'https'} and parsed.hostname: return
    except ValueError:
        pass
    raise ValidationError('Ingresá una URL http/https válida.')

def validate_contact_url(form, field):
    value = (field.data or '').strip()
    if not value: return
    try:
        if any(character in value for character in "\\\r\n\t"): raise ValueError('invalid URL')
        parsed = urlsplit(value)
        if parsed.scheme.lower() in {'http', 'https'} and parsed.hostname:
            return
        address = parsed.path
        if parsed.scheme.lower() == 'mailto' and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', address) and not parsed.query and not parsed.fragment:
            return
    except ValueError:
        pass
    raise ValidationError('Ingresá una URL http/https o un enlace mailto válido.')


class AdminProfileForm(FlaskForm):
    full_name = StringField('Nombre completo', validators=[Optional(), Length(max=160)])
    headline = StringField('Titular profesional', validators=[Optional(), Length(max=180)])
    introduction = TextAreaField('Presentación', validators=[Optional(), Length(max=5000)])
    about = TextAreaField('Acerca de mí', validators=[Optional(), Length(max=10000)])
    location = StringField('Ubicación para el mapa', validators=[Optional(), Length(max=160)])
    photo = FileField('Fotografía de perfil')
    remove_photo = BooleanField('Quitar fotografía actual')
    banner = FileField('Banner')
    remove_banner = BooleanField('Quitar banner actual')
    cv = FileField('Currículum PDF')
    remove_cv = BooleanField('Quitar CV actual')
    submit = SubmitField('Guardar perfil')

class ExperienceForm(FlaskForm):
    company = StringField('Empresa', validators=[DataRequired(), Length(max=160)])
    position = StringField('Cargo', validators=[DataRequired(), Length(max=160)])
    start_date = DateField('Fecha de inicio', validators=[DataRequired()], format='%Y-%m-%d')
    end_date = DateField('Fecha de fin (opcional)', validators=[Optional()], format='%Y-%m-%d')
    description = TextAreaField('Descripción', validators=[Optional(), Length(max=10000)])
    activities = TextAreaField('Actividades realizadas', validators=[Optional(), Length(max=10000)])
    sort_order = IntegerField('Orden', validators=[Optional(), NumberRange(min=0, max=100000)])
    submit = SubmitField('Guardar experiencia')
    validate_end_date = validate_dates

class EducationForm(FlaskForm):
    institution = StringField('Institución', validators=[DataRequired(), Length(max=180)])
    qualification = StringField('Título o formación', validators=[DataRequired(), Length(max=180)])
    description = TextAreaField('Descripción', validators=[Optional(), Length(max=10000)])
    start_date = DateField('Fecha de inicio', validators=[DataRequired()], format='%Y-%m-%d')
    end_date = DateField('Fecha de finalización (opcional)', validators=[Optional()], format='%Y-%m-%d')
    status = SelectField('Estado', choices=[SelectChoice('in_progress', 'En curso'), SelectChoice('completed', 'Finalizado')], validators=[DataRequired()])
    sort_order = IntegerField('Orden', validators=[Optional(), NumberRange(min=0, max=100000)])
    institution_logo = FileField('Logo de la institución')
    remove_institution_logo = BooleanField('Quitar logo actual')
    submit = SubmitField('Guardar formación')
    validate_end_date = validate_dates

class SkillForm(FlaskForm):
    name = StringField('Habilidad', validators=[DataRequired(), Length(max=100)])
    category = SelectField('Categoría', choices=[SelectChoice('hard', 'Hard Skill'), SelectChoice('soft', 'Soft Skill')], validators=[DataRequired()])
    group_name = StringField('Subcategoría (opcional)', validators=[Optional(), Length(max=100)])
    level = IntegerField('Nivel (0–100)', validators=[DataRequired(), NumberRange(min=0, max=100)])
    sort_order = IntegerField('Orden', validators=[Optional(), NumberRange(min=0, max=100000)])
    submit = SubmitField('Guardar habilidad')

class ProjectForm(FlaskForm):
    name = StringField('Nombre', validators=[DataRequired(), Length(max=160)])
    description = TextAreaField('Descripción', validators=[DataRequired(), Length(max=20000)])
    completed_on = DateField('Fecha de realización', validators=[Optional()], format='%Y-%m-%d')
    repository_url = StringField('Enlace GitHub', validators=[Optional(), Length(max=500), validate_http_url])
    demo_url = StringField('Enlace demo', validators=[Optional(), Length(max=500), validate_http_url])
    sort_order = IntegerField('Orden', validators=[Optional(), NumberRange(min=0, max=100000)])
    technology_ids = SelectMultipleField('Tecnologías existentes', coerce=int, validators=[Optional()])
    new_technology = StringField('Crear otra tecnología (opcional)', validators=[Optional(), Length(max=80)])
    image = FileField('Portada')
    remove_image = BooleanField('Quitar portada actual')
    submit = SubmitField('Guardar proyecto')

class SocialLinkForm(FlaskForm):
    label = StringField('Nombre', validators=[DataRequired(), Length(max=80)])
    url = StringField('URL (http/https o mailto)', validators=[DataRequired(), Length(max=500), validate_contact_url])
    icon = StringField('Clase de icono Font Awesome', validators=[Optional(), Length(max=80)])
    sort_order = IntegerField('Orden', validators=[Optional(), NumberRange(min=0, max=100000)])
    submit = SubmitField('Guardar contacto')

class TechnologyForm(FlaskForm):
    name = StringField('Nombre de tecnología', validators=[DataRequired(), Length(max=80)])
    submit = SubmitField('Guardar tecnología')

class DeleteForm(FlaskForm):
    submit = SubmitField('Eliminar')
