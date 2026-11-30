"""Shared CRUD operations with small specializations for profile and projects."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
import re
import unicodedata
from sqlalchemy import String, Text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from ..extensions import db
from ..models import Profile, Project, Skill, Technology
from ..normalization import canonical_text
from .files import FileStorageService, UploadError

class AdminOperationError(ValueError):
    """Safe message suitable for an administrator flash notification."""

@dataclass(frozen=True)
class ResourceSpec:
    model: type
    form_class: type
    fields: tuple
    columns: tuple
    files: dict
    order_by: tuple = ()

class BaseCrudService(ABC):
    # ABSTRACCIÓN: cada recurso define cómo obtiene su registro y cómo crea uno.
    def __init__(self, spec):
        self.spec = spec
        self.files = FileStorageService()

    @abstractmethod
    def get_record(self, record_id=None):
        raise NotImplementedError

    @abstractmethod
    def create_record(self):
        raise NotImplementedError

    def list_records(self):
        query = self.spec.model.query
        if self.spec.order_by:
            query = query.order_by(*self.spec.order_by)
        return query.all()

    def apply_extra_fields(self, record, form):
        """Polymorphic extension point for resource-specific fields."""

    def save(self, form, record=None):
        record = record or self.create_record()
        old_files, new_files = [], []
        try:
            for input_name, config in self.spec.files.items():
                old_name = getattr(record, config['column'])
                upload = getattr(form, input_name).data
                remove = getattr(form, config['remove']).data
                if upload and upload.filename:
                    saved_name = self.files.save(upload, config['purpose'])
                    new_files.append(saved_name)
                    setattr(record, config['column'], saved_name)
                    if old_name: old_files.append(old_name)
                elif remove and old_name:
                    setattr(record, config['column'], None)
                    old_files.append(old_name)

            for field_name in self.spec.fields:
                value = getattr(form, field_name).data
                if field_name == 'sort_order' and value is None:
                    value = 0
                column = self.spec.model.__table__.columns.get(field_name)
                if value is None and column is not None and not column.nullable and isinstance(column.type, (String, Text)):
                    value = ''
                if isinstance(value, str) and field_name in {'url', 'repository_url', 'demo_url'}:
                    value = value.strip() or None
                setattr(record, field_name, value)

            self.apply_extra_fields(record, form)
            db.session.add(record)
            db.session.commit()
        except (UploadError, AdminOperationError, ValueError, SQLAlchemyError) as exc:
            db.session.rollback()
            for saved_name in new_files:
                self.files.delete(saved_name)
            if isinstance(exc, AdminOperationError): raise
            if isinstance(exc, UploadError): raise AdminOperationError(str(exc)) from exc
            if isinstance(exc, IntegrityError):
                raise AdminOperationError('No se pudo guardar: ya existe un registro duplicado o hay datos relacionados.') from exc
            if isinstance(exc, SQLAlchemyError):
                raise AdminOperationError('No se pudo guardar por un error de base de datos. Revisá los datos e intentá otra vez.') from exc
            raise AdminOperationError(str(exc)) from exc
        for old_name in old_files:
            self.files.delete(old_name)
        return record

    def delete(self, record):
        old_files = [getattr(record, config['column']) for config in self.spec.files.values()]
        try:
            self.before_delete(record)
            db.session.delete(record)
            db.session.commit()
        except AdminOperationError:
            db.session.rollback()
            raise
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise AdminOperationError('No se pudo eliminar por un error de base de datos.') from exc
        for old_name in old_files:
            self.files.delete(old_name)

    def before_delete(self, record):
        """Optional rule hook; resources can refuse unsafe deletion."""

class ModelCrudService(BaseCrudService):
    # HERENCIA: los modelos tabulares comparten resolución y creación genéricas.
    def get_record(self, record_id=None):
        return db.get_or_404(self.spec.model, record_id)
    def create_record(self):
        return self.spec.model()

class ProfileCrudService(ModelCrudService):
    # Especializa el CRUD genérico con el singleton encapsulado del perfil.
    def get_record(self, record_id=None):
        return Profile.get_or_create()
    def create_record(self):
        return Profile.get_or_create()

class ProjectCrudService(ModelCrudService):
    # POLIMORFISMO: el CRUD común llama este hook; proyectos resuelven tecnologías M:N.
    def apply_extra_fields(self, record, form):
        selected_ids = form.technology_ids.data or []
        technologies = Technology.query.filter(Technology.id.in_(selected_ids)).all() if selected_ids else []
        if len(technologies) != len(set(selected_ids)):
            raise AdminOperationError('Una de las tecnologías seleccionadas ya no existe.')
        new_name = (form.new_technology.data or '').strip()
        if new_name:
            normalized_name = canonical_text(new_name)
            matches = next((item for item in Technology.query.all()
                            if canonical_text(item.name) == normalized_name), None)
            technology = matches or Technology(name=new_name, slug=self._unique_slug(new_name))
            if matches is None: db.session.add(technology)
            if technology.id not in {item.id for item in technologies}:
                technologies.append(technology)
        record.technologies = technologies

    def _unique_slug(self, name):
        ascii_name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
        base = re.sub(r'[^a-z0-9]+', '-', ascii_name).strip('-')[:80] or 'technology'
        candidate, suffix = base, 2
        while Technology.query.filter_by(slug=candidate).first():
            candidate = f'{base[:75]}-{suffix}'
            suffix += 1
        return candidate

class TechnologyCrudService(ModelCrudService):
    def apply_extra_fields(self, record, form):
        # The slug is generated by the service; administrators only need the display name.
        duplicates = [item for item in Technology.query.all()
                      if item.id != record.id and canonical_text(item.name) == canonical_text(record.name)]
        if duplicates:
            raise AdminOperationError('Ya existe una tecnología con ese nombre (sin distinguir acentos o mayúsculas).')
        old_name = db.session.get(Technology, record.id).name if record.id else None
        if not record.slug or old_name != record.name:
            ascii_name = unicodedata.normalize('NFKD', record.name).encode('ascii', 'ignore').decode().lower()
            base = re.sub(r'[^a-z0-9]+', '-', ascii_name).strip('-')[:80] or 'technology'
            candidate, suffix = base, 2
            while Technology.query.filter(Technology.slug == candidate, Technology.id != record.id if record.id else True).first():
                candidate = f'{base[:75]}-{suffix}'
                suffix += 1
            record.slug = candidate

    def before_delete(self, record):
        if record.projects:
            raise AdminOperationError(f'No se puede eliminar: está asociada a {len(record.projects)} proyecto(s).')

class SkillCrudService(ModelCrudService):
    """Apply portable case/accent-insensitive uniqueness before database collation rules."""
    def apply_extra_fields(self, record, form):
        duplicates = [item for item in Skill.query.all()
                      if item.id != record.id and item.category == record.category
                      and canonical_text(item.name) == canonical_text(record.name)]
        if duplicates:
            raise AdminOperationError('Ya existe una habilidad con ese nombre y categoría (sin distinguir acentos o mayúsculas).')
