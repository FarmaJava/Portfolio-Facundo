# Portfolio Full Stack

Aplicación de portfolio con Flask, Jinja2, SQLAlchemy y MariaDB/MySQL. Incluye una vista pública, autenticación administrativa, panel CRUD y edición desde modales sobre el portfolio. El despliegue todavía queda a cargo del usuario; el proyecto no se considera publicado.

## Requisitos

- Python 3.14 (fijado en `.python-version`; Clever Cloud también requiere `CC_PYTHON_VERSION=3.14`).
- MariaDB 10.11 local o MySQL 8.0.16+/Percona Server compatible.
- Git y pip.

## Instalación local (PowerShell)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Editá `.env` con valores locales. Generá una clave aleatoria, por ejemplo:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

No copies este valor al repositorio. `.env` está excluido por `.gitignore`.

## Variables de entorno

| Variable | Uso |
| --- | --- |
| `FLASK_CONFIG` | `development` local; `production` en hosting. |
| `SECRET_KEY` | Clave aleatoria para sesiones y CSRF; producción exige 32 caracteres o más. |
| `DATABASE_URL` | URI SQLAlchemy para MySQL/MariaDB. `mysql://` se convierte a `mysql+pymysql://` y agrega `charset=utf8mb4`. |
| `MYSQL_ADDON_URI` | Alternativa URI si el proveedor la entrega. Clever Cloud actualmente documenta variables MySQL individuales; también se aceptan `MYSQL_ADDON_HOST`, `MYSQL_ADDON_PORT`, `MYSQL_ADDON_DB`, `MYSQL_ADDON_USER`, `MYSQL_ADDON_PASSWORD`. |
| `SESSION_COOKIE_SECURE` | `true` en HTTPS de producción; `false` solo para desarrollo HTTP local. |
| `UPLOAD_FOLDER` | Carpeta de archivos; por defecto `instance/uploads`. En hosting, apuntar a almacenamiento persistente. |
| `MAX_CONTENT_LENGTH` | Tamaño total máximo de una solicitud multipart en bytes (por defecto 9 MiB). |
| `DB_POOL_SIZE` | Conexiones por proceso Gunicorn (por defecto 1 para MySQL). |
| `DB_MAX_OVERFLOW` | Conexiones adicionales temporales (por defecto 0). |
| `DB_POOL_RECYCLE` | Reciclar conexión después de segundos (por defecto 1800). `pool_pre_ping` queda activo. |
| `CC_PYTHON_VERSION` | Clever Cloud: fijar `3.14`. |
| `CC_PYTHON_MODULE` | Clever Cloud: `wsgi:app`. |
| `CC_PYTHON_BACKEND` | Clever Cloud: `gunicorn` (uWSGI no arranca con Python 3.14 según documentación de la plataforma). |

## Configurar MariaDB local

Creá una base y un usuario dedicados con permisos sobre esa base. Ejemplo en una consola MariaDB:

```sql
CREATE DATABASE portfolio CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'portfolio_app'@'localhost' IDENTIFIED BY 'CAMBIAR_POR_UNA_CLAVE_FUERTE';
GRANT ALL PRIVILEGES ON portfolio.* TO 'portfolio_app'@'localhost';
FLUSH PRIVILEGES;
```

En `.env`:

```dotenv
FLASK_CONFIG=development
SECRET_KEY=PEGAR_UNA_CLAVE_ALEATORIA_LOCAL
DATABASE_URL=mysql+pymysql://portfolio_app:CLAVE_URL_ENCODED@localhost:3306/portfolio?charset=utf8mb4
SESSION_COOKIE_SECURE=false
```

Si la contraseña contiene caracteres reservados de URL (`@`, `:`, `/`, `#`, etc.), codificalos como percent-encoding o usá una contraseña URL-safe. No reutilices una clave real del ejemplo.

## Migraciones y administrador

```powershell
flask --app run.py db upgrade
flask --app run.py check-db
flask --app run.py create-admin
```

`create-admin` solicita usuario y contraseña en la terminal y no existe registro público. No ejecutes `db init`: las migraciones ya están versionadas.

## Ejecutar localmente

```powershell
flask --app run.py run --debug
```

Portfolio: `http://127.0.0.1:5000/`; login: `/auth/login`; administración: `/admin/`. `--debug` es solo para desarrollo.

Para previsualizar contenido claramente ficticio: `flask --app run.py seed-demo`; para quitar esos registros: `flask --app run.py clear-demo`.

## Pruebas

```powershell
pip install -r requirements-dev.txt
pytest
```

Las pruebas configuradas usan SQLite en memoria; la base principal de la aplicación continúa siendo MySQL/MariaDB. `check-db` se ejecuta contra `DATABASE_URL`/variables reales y comprueba conexión, motor, tablas, claves foráneas, InnoDB y migración.

## Estructura

```text
app/                 Factory, extensiones, modelos, formularios, rutas, servicios y templates
migrations/          Historial Alembic/Flask-Migrate
tests/               Pruebas pytest
docs/                Documentación técnica, despliegue y diagramas
config.py            Configuración y resolución de variables de entorno
run.py               Punto de entrada de desarrollo y Flask CLI
wsgi.py              Objeto WSGI para Gunicorn/hosting
Procfile             Comando de arranque compatible con PaaS que usa Procfile
requirements.txt     Dependencias de ejecución y Gunicorn
requirements-dev.txt Dependencias de ejecución más pytest
```

## Despliegue

La guía está en [docs/despliegue.md](docs/despliegue.md). Recomendación actual para esta consigna: Clever Cloud, por compatibilidad nativa con Flask/Python 3.14 y proximidad a la base MySQL indicada. El despliegue real, el alta de base y la URL pública todavía deben realizarlos y verificarlos ustedes.

Antes de seguir, revisar [la documentación oficial de despliegue](https://www.clever.cloud/developers/doc/deploy/applications/python/pip) y los [precios vigentes](https://www.clever.cloud/pricing/). Las condiciones de planes, disponibilidad regional y precio pueden cambiar.

## Documentación para entregar

- [Documento técnico](docs/documentacion-tecnica.md)
- [Diagramas Mermaid e imágenes SVG](docs/diagramas.md)
- [Guía de despliegue](docs/despliegue.md)
- [Exportar la documentación a PDF](docs/exportar-pdf.md)

Los textos ` [COMPLETAR] ` señalan datos que debe agregar el autor (capturas, datos personales y URL final); no se inventaron.
