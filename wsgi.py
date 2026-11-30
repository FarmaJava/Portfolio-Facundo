"""Production WSGI entry point used by Gunicorn and compatible PaaS runtimes."""
from app import create_app

app = create_app()
