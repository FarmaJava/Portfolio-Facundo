# Portfolio Full Stack — backend

Backend Flask para el proyecto integrador. La interfaz pública completa y el dashboard visual se desarrollarán en etapas posteriores.

## Requisitos

Python 3.11+ (recomendado), MySQL 8+ y pip. En PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Editá `.env`: definí `SECRET_KEY` con un secreto aleatorio y `DATABASE_URL` con el usuario, contraseña, host, puerto y base MySQL. Creá previamente la base con `utf8mb4`, por ejemplo `CREATE DATABASE portfolio CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`. Para Clever Cloud se puede usar `MYSQL_ADDON_URI` provista por el servicio, sin guardar credenciales en el repositorio.

## Migraciones

```powershell
flask --app run.py db init
flask --app run.py db migrate -m "initial schema"
flask --app run.py db upgrade
```

Revisá la migración autogenerada antes de aplicarla a una base de producción. `db init` se ejecuta una sola vez para inicializar el repositorio de migraciones.

## Administrador

```powershell
flask --app run.py create-admin
```

El comando solicita usuario y contraseña en la terminal, oculta la contraseña, pide confirmación y exige al menos 12 caracteres. No existe registro público.

## Ejecutar

```powershell
flask --app run.py run --debug
```

Portfolio público: `/`; CV: `/cv`; salud: `/health`; autenticación: `/auth/login`; endpoint administrativo protegido: `/admin/`; lectura base de perfil: `/api/profile`.

Para probar el aspecto con datos explícitamente ficticios: `flask --app run.py seed-demo`. Para borrarlos: `flask --app run.py clear-demo`.

## Pruebas

```powershell
pytest
```

Las pruebas usan SQLite en memoria; la configuración normal conserva MySQL como base principal.
