import click
from getpass import getpass
from sqlalchemy.exc import IntegrityError
from .extensions import db
from .models import User, Profile

def register_cli(app):
    @app.cli.command('create-admin')
    @click.option('--username', prompt='Nombre de usuario')
    def create_admin(username):
        """Create the first administrator; prompts for password without echo."""
        username = username.strip()
        if not username or len(username) > 80: raise click.ClickException('Usuario inválido (1 a 80 caracteres).')
        if User.query.filter_by(username=username).first(): raise click.ClickException('Ese usuario ya existe.')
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
