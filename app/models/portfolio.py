"""Portfolio content models and normalized project/technology association."""
from ..extensions import db
from .base import TimestampedEntity

class Profile(TimestampedEntity):
    __tablename__ = 'profile'
    id = db.Column(db.Integer, primary_key=True, default=1)
    full_name = db.Column(db.String(160), nullable=False, default='')
    headline = db.Column(db.String(180), nullable=False, default='')
    introduction = db.Column(db.Text, nullable=False, default='')
    about = db.Column(db.Text, nullable=False, default='')
    location = db.Column(db.String(160))
    banner_filename = db.Column(db.String(255))
    photo_filename = db.Column(db.String(255))
    cv_filename = db.Column(db.String(255))
    @classmethod
    def get_primary(cls):
        return cls.query.order_by(cls.id).first()

    @classmethod
    def get_or_create(cls):
        # ENCAPSULAMIENTO: centraliza el acceso al único perfil y evita crear otro desde las rutas.
        """Return the existing primary profile, creating it only when absent.

        All application code that needs a profile must use this method instead
        of constructing Profile directly; it is the singleton boundary.
        """
        profile = cls.get_primary()
        if profile is None:
            profile = cls(id=1)
            db.session.add(profile)
            db.session.flush()
        return profile
    def display_label(self): return self.full_name or 'Perfil principal'

class Experience(TimestampedEntity):
    __tablename__ = 'experiences'
    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(160), nullable=False)
    position = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    activities = db.Column(db.Text)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (db.CheckConstraint('end_date IS NULL OR end_date >= start_date', name='ck_experience_dates'),)
    def display_label(self): return f'{self.position} · {self.company}'

class Education(TimestampedEntity):
    __tablename__ = 'education'
    id = db.Column(db.Integer, primary_key=True)
    institution = db.Column(db.String(180), nullable=False)
    institution_logo_filename = db.Column(db.String(255))
    qualification = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    status = db.Column(db.Enum('in_progress', 'completed', name='education_status', validate_strings=True), nullable=False, default='in_progress')
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (db.CheckConstraint('end_date IS NULL OR end_date >= start_date', name='ck_education_dates'),)
    def display_label(self): return f'{self.qualification} · {self.institution}'

class Skill(TimestampedEntity):
    __tablename__ = 'skills'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.Enum('hard', 'soft', name='skill_category', validate_strings=True), nullable=False)
    group_name = db.Column(db.String(100))
    level = db.Column(db.SmallInteger, nullable=False, default=50)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (db.CheckConstraint('level >= 0 AND level <= 100', name='ck_skill_level'), db.UniqueConstraint('name', 'category', name='uq_skill_name_category'))
    def display_label(self): return self.name

class Project(TimestampedEntity):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(255))
    completed_on = db.Column(db.Date)
    repository_url = db.Column(db.String(500))
    demo_url = db.Column(db.String(500))
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    technologies = db.relationship('Technology', secondary='project_technologies',
                                  back_populates='projects', order_by='Technology.name')
    def display_label(self): return self.name

class Technology(TimestampedEntity):
    __tablename__ = 'technologies'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(90), unique=True, nullable=False)
    projects = db.relationship('Project', secondary='project_technologies',
                               back_populates='technologies', order_by='Project.name')
    def display_label(self): return self.name

class ProjectTechnology(db.Model):
    __tablename__ = 'project_technologies'
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True)
    technology_id = db.Column(db.Integer, db.ForeignKey('technologies.id', ondelete='CASCADE'), primary_key=True)

class SocialLink(TimestampedEntity):
    __tablename__ = 'social_links'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(80), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    icon = db.Column(db.String(80))
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    def display_label(self): return self.label
