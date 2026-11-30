import click
from getpass import getpass
from sqlalchemy.exc import IntegrityError
from .extensions import db
from .models import User, Profile

def register_cli(app):
    @app.cli.command('check-db')
    @click.option('--verbose', is_flag=True, help='Incluye el traceback de los diagnósticos fallidos.')
    def check_db(verbose):
        """Check connectivity, schema, migration head and MariaDB table engines."""
        from .services.database_check import run_database_checks
        results = run_database_checks(verbose=verbose)
        failed = False
        for label, passed, details in results:
            if passed is None:
                prefix = click.style('N/A', fg='yellow')
            elif passed:
                prefix = click.style('OK', fg='green')
            else:
                prefix = click.style('ERROR', fg='red')
                failed = True
            click.echo(f'[{prefix}] {label}: {details}')
        if failed:
            raise click.ClickException('La comprobación encontró problemas.')

    @app.cli.command('create-admin')
    @click.option('--username', prompt='Nombre de usuario')
    def create_admin(username):
        """Create the first administrator; prompts for password without echo."""
        username = username.strip()
        if not username or len(username) > 80: raise click.ClickException('Usuario inválido (1 a 80 caracteres).')
        if any(user.username.lower() == username.lower() for user in User.query.all()):
            raise click.ClickException('Ese usuario ya existe.')
        password = getpass('Contraseña (mínimo 12 caracteres): ')
        confirm = getpass('Repetir contraseña: ')
        if password != confirm: raise click.ClickException('Las contraseñas no coinciden.')
        try:
            user = User(username=username, password=password)
            db.session.add(user)
            Profile.get_or_create()
            db.session.commit()
        except ValueError as exc:
            db.session.rollback(); raise click.ClickException(str(exc))
        except IntegrityError as exc:
            db.session.rollback(); raise click.ClickException('No se pudo crear el usuario por una restricción de base de datos.') from exc
        click.echo(f'Administrador "{username}" creado.')


    @app.cli.command('seed-demo')
    def seed_demo():
        """Add visibly provisional showcase content without overwriting a real profile."""
        from datetime import date
        from .models import Experience, Education, Skill, Project, Technology, SocialLink
        marker = '[PROVISIONAL]'
        profile = Profile.get_primary()
        if profile and any((profile.full_name, profile.headline, profile.introduction, profile.about,
                            profile.location, profile.photo_filename, profile.banner_filename, profile.cv_filename)):
            raise click.ClickException('El perfil ya tiene contenido. seed-demo no lo sobrescribe.')
        if any(project.name.startswith(marker) for project in Project.query.all()):
            raise click.ClickException('Ya existen datos demo; usa clear-demo antes de repetir seed-demo.')
        try:
            profile = Profile.get_or_create()
            profile.full_name = f'{marker} Perfil de demostración'
            profile.headline = f'{marker} Estudiante de desarrollo web'
            profile.introduction = f'{marker} Texto de muestra para previsualizar el portfolio. No es información personal real.'
            profile.about = f'{marker} Este texto es ilustrativo y debe reemplazarse por una presentación personal real.'
            profile.location = f'{marker} Córdoba, Argentina (ubicación de ejemplo)'

            db.session.add_all([
                Experience(company=f'{marker} Empresa de ejemplo', position=f'{marker} Desarrollador/a trainee',
                           description=f'{marker} Experiencia ficticia para revisar la presentación visual.',
                           activities=f'{marker} Actividades de ejemplo', start_date=date(2024, 3, 1), sort_order=0),
                Education(institution=f'{marker} Instituto de ejemplo', qualification=f'{marker} Formación técnica',
                          description=f'{marker} Registro de muestra, no representa estudios reales.',
                          start_date=date(2024, 3, 1), status='in_progress', sort_order=0),
                Skill(name=f'{marker} Python', category='hard', level=72, sort_order=0),
                Skill(name=f'{marker} Trabajo en equipo', category='soft', level=82, sort_order=0),
                SocialLink(label=f'{marker} Enlace de demostración', url='https://example.com/',
                           icon='fa-solid fa-link', sort_order=0),
            ])
            python = Technology(name=f'{marker} Python', slug='provisional-python')
            flask = Technology(name=f'{marker} Flask', slug='provisional-flask')
            project = Project(name=f'{marker} Proyecto de muestra',
                              description=f'{marker} Tarjeta demostrativa. Reemplazar por un proyecto real.',
                              completed_on=date(2025, 1, 1), sort_order=0,
                              technologies=[python, flask])
            db.session.add(project)
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise click.ClickException(f'No se pudieron crear los datos demo: {exc}') from exc
        click.echo('Contenido [PROVISIONAL] creado. No representa datos personales reales.')

    @app.cli.command('clear-demo')
    def clear_demo():
        """Remove only rows that still carry the explicit provisional marker."""
        from .models import Experience, Education, Skill, Project, Technology, SocialLink
        marker = '[PROVISIONAL]'
        # Python prefix matching is case-sensitive, unlike common MariaDB collations.
        projects = [project for project in Project.query.all() if project.name.startswith(marker)]
        for project in projects:
            db.session.delete(project)
        for model, field in ((Experience, Experience.position), (Education, Education.qualification),
                             (Skill, Skill.name), (Technology, Technology.name), (SocialLink, SocialLink.label)):
            for row in model.query.all():
                if not (getattr(row, field.key) or '').startswith(marker):
                    continue
                db.session.delete(row)
        profile = Profile.query.filter_by(full_name=f'{marker} Perfil de demostración').first()
        if profile:
            profile.full_name = profile.headline = profile.introduction = profile.about = profile.location = ''
            profile.banner_filename = profile.photo_filename = profile.cv_filename = None
        try:
            db.session.commit()
        except Exception as exc:
            db.session.rollback()
            raise click.ClickException(f'No se pudieron quitar los datos demo: {exc}') from exc
        click.echo('Se eliminaron las filas marcadas [PROVISIONAL]. El contenido sin esa marca se conservó.')
