# Portfolio Full Stack — backend

Aplicación Flask del proyecto integrador: portfolio público y panel administrativo. La etapa actual cubre el CRUD del panel; los controles inline y modales desde la vista pública quedan para la etapa 4B.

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

Las migraciones ya están inicializadas en este repositorio. No ejecutes `db init`. Para aplicar cambios pendientes a una base configurada:

```powershell
flask --app run.py db upgrade
```

Revisá cada migración nueva antes de aplicarla a producción.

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

## Panel de administración

Ingresá desde `/auth/login`. El sidebar permite editar perfil, experiencias, educación, habilidades, proyectos, redes/contactos y tecnologías. Las tecnologías se incorporan desde el formulario de proyectos; no se pueden borrar mientras estén asociadas. Cada POST usa CSRF.

Las imágenes y el CV se guardan bajo `instance/uploads`, fuera de `static`. Configurá `SESSION_COOKIE_SECURE=true` cuando el sitio esté servido sobre HTTPS.

El campo `skills.group_name` requiere la migración nueva `b91d48e2f6ac` (después de `a02661f96168`). Aplicala con:

```powershell
flask --app run.py db upgrade
```

## Pruebas

```powershell
pytest
```

Las pruebas usan SQLite en memoria; la configuración normal conserva MySQL como base principal.
