# Preparación de despliegue

> Estado: guía operativa. El proyecto aún no está publicado. No se configuró una cuenta, no se creó la base remota y no se ejecutó ningún despliegue.

## Plataformas compatibles y recomendación

| Plataforma | Adecuación | Condiciones/limitaciones que deben revalidarse |
| --- | --- | --- |
| **Clever Cloud (recomendada)** | Flask/Python nativo, Gunicorn WSGI, versión 3.14 admitida; ofrece add-on MySQL. La app y la base quedan en el mismo proveedor. | El precio depende de instancias y add-ons; la oferta de créditos gratis para probar no equivale a hosting gratuito permanente. El add-on MySQL DEV es gratis para pruebas, compartido, de menor rendimiento y sin backups ni SLA; no es una opción sólida para dejar una entrega online de forma confiable. No encontré en la documentación una suspensión por inactividad de la app; confirmar las condiciones de disponibilidad/costo en la cuenta antes de usarla. |
| Render | Web Service Python/Flask y conexión saliente a una base MySQL externa, como Clever. | La instancia Free duerme tras 15 minutos sin tráfico y suele tardar alrededor de un minuto en despertar; puede reiniciarse y no tiene disco persistente ni shell. La documentación advierte que tráfico saliente inusualmente alto —incluidas conexiones a bases externas— puede suspender un Free Web Service. El disco persistente requiere plan pago. |
| Railway | Puede ejecutar Flask y ofrece MySQL administrado; también puede apuntar a una base MySQL externa si su conectividad y reglas lo permiten. | Free incluye USD 1 mensual de uso y los servicios duermen tras 5–10 minutos sin tráfico saliente; al agotar crédito se detienen. Trial de USD 5 es temporal, no un plan continuo. La conexión a Clever requiere probar acceso de red del plan/cuenta. |

Recomiendo **Clever Cloud para esta entrega**, porque cumple la combinación requerida (Flask visible en web y MySQL en Clever), admite Python 3.14/Gunicorn y permite ejecutar comandos dentro de una instancia. El plan MySQL DEV gratuito es solo para ensayo y no incluye backups/SLA: confirmar el plan que se usará, precio total, región, disponibilidad y límites de conexión. **Los planes, límites, versiones y precios cambian; verificá las condiciones vigentes en cada web oficial antes de decidir.**

Fuentes oficiales consultadas el 30-11-2026:

- [Clever Cloud: despliegue Python con pip y Gunicorn](https://www.clever.cloud/developers/doc/deploy/applications/python/pip), [versiones Python](https://www.clever.cloud/doc/python/python_apps/) y [precios](https://www.clever.cloud/pricing/).
- [Clever Cloud: MySQL, versiones y plan DEV](https://www.clever.cloud/developers/doc/deploy/databases/mysql).
- [Clever Cloud: SSH/CLI](https://www.clever.cloud/developers/doc/manage/ssh-access/).
- [Render: Python version](https://render.com/docs/python-version), [servicios Free y límites](https://render.com/docs/free) y [filesystem/discos](https://render.com/docs/faq).
- [Railway: Free plan](https://docs.railway.com/pricing/free-plan), [planes/precios](https://docs.railway.com/pricing/plans).
- [Gunicorn: instalación y requisito de Python](https://gunicorn.org/install/).

## Compatibilidad de Python y dependencias

- `.python-version` fija Python `3.14`. Render acepta ese formato y Clever Cloud tiene `CC_PYTHON_VERSION=3.14`.
- Clever Cloud documenta que uWSGI incluido no arranca con Python 3.14. Por eso `gunicorn` está agregado a `requirements.txt` y se debe elegir `CC_PYTHON_BACKEND=gunicorn`.
- Gunicorn requiere Python 3.12 o posterior; Python 3.14 satisface ese requisito. El backend `wsgi:app` está en [wsgi.py](../wsgi.py). En Windows, la dependencia tiene un marcador de plataforma y no se instala localmente porque Gunicorn es un servidor POSIX; desarrollo local sigue usando Flask CLI.
- Las dependencias instaladas en el entorno local se comprobaron con Python 3.14.3; los paquetes del proyecto (Flask, Flask-SQLAlchemy/Migrate, Flask-Login/WTF, PyMySQL, Pillow, email-validator y pypdf) instalaron en ese entorno. Gunicorn no estaba instalado en el entorno de trabajo, por lo que su instalación en la plataforma no fue ensayada desde aquí; la guía oficial de Clever Cloud exige incluirlo en `requirements.txt` si se selecciona.
- El entorno local confirmado por el usuario es MariaDB 10.11. Clever Cloud MySQL usa Percona Server compatible con MySQL; las bases nuevas se ofrecen en MySQL 8.4/9.7 LTS, mientras que 8.0 aparece EOL en documentación actual. No afirmo una verificación de conexión contra ese add-on; el usuario la realizará con `check-db`.

La aplicación requiere un URI SQLAlchemy con driver PyMySQL. `config.py` acepta `DATABASE_URL`, `MYSQL_ADDON_URI` (si se suministra) o las variables MySQL individuales que Clever Cloud lista actualmente. Convierte `mysql://` en `mysql+pymysql://` y agrega `charset=utf8mb4` sin borrar parámetros existentes.

## Archivos de arranque y conexiones

- `wsgi.py`: crea y expone `app` para el servidor WSGI.
- `requirements.txt`: dependencias de ejecución, incluido Gunicorn.
- `requirements-dev.txt`: runtime más pytest.
- `Procfile`: comando estándar para PaaS que lee Procfile; Clever Cloud usa su configuración Python por variables.
- `.python-version`: versión base para plataformas que leen ese archivo.

Para MySQL, `create_app()` configura SQLAlchemy con `pool_size=1`, `max_overflow=0`, `pool_recycle=1800` y `pool_pre_ping=True`. Cada proceso Gunicorn mantiene como máximo una conexión abierta/una conexión del pool; `max_overflow=0` evita crear conexiones temporales fuera de ese cupo. `pool_pre_ping` detecta conexiones que el servidor cerró antes de reutilizarlas, y `pool_recycle` renueva conexiones de larga vida. Esto reduce el uso concurrente de conexiones en planes compartidos.

El límite total aproximado es `pool_size × workers × instancias` (más conexiones de migraciones/CLI y de otros clientes). La configuración propuesta en Clever Cloud usa dos workers, lo que da un máximo normal de dos conexiones por instancia. Si se escala a más instancias, vuelve a multiplicarse; no aumentes workers/pool sin consultar el límite real del add-on. SQLite de tests no recibe estas opciones específicas de MySQL.

## Variables que configurar en Clever Cloud

En Console → aplicación → Environment variables. No guardar secretos en el repositorio.

| Variable | Valor/nota |
| --- | --- |
| `FLASK_CONFIG` | `production` |
| `SECRET_KEY` | Token aleatorio, mínimo 32 caracteres; generarlo localmente con `python -c "import secrets; print(secrets.token_urlsafe(48))"`, y pegarlo como variable privada. |
| `DATABASE_URL` | Opcional, URI `mysql+pymysql://USUARIO:URL_ENCODED_PASSWORD@HOST:PUERTO/BASE?charset=utf8mb4`. Si no se define, el código arma el URI con las variables `MYSQL_ADDON_HOST`, `MYSQL_ADDON_PORT`, `MYSQL_ADDON_DB`, `MYSQL_ADDON_USER`, `MYSQL_ADDON_PASSWORD` del add-on. `DATABASE_URL` tiene prioridad. |
| `MYSQL_ADDON_URI` | Alternativa solo si la consola/entorno realmente proporciona una URI completa; el código también la normaliza. La referencia oficial actual de Clever Cloud lista variables individuales para MySQL, no `MYSQL_ADDON_URI`. |
| `SESSION_COOKIE_SECURE` | `true`, dado que la app debe servirse por HTTPS. |
| `CC_PYTHON_VERSION` | `3.14` |
| `CC_PYTHON_MODULE` | `wsgi:app` |
| `CC_PYTHON_BACKEND` | `gunicorn` |
| `CC_UWSGI_WORKERS` | Aunque el nombre es histórico, la documentación de Clever indica que ajusta los workers de Gunicorn también; empezar con `2` para limitar procesos/conexiones. Si la versión de runtime no lo respeta, ajustar la configuración indicada por la documentación de esa versión. |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` / `DB_POOL_RECYCLE` | Opcional: `1`, `0`, `1800`; son los valores predeterminados del código para MySQL. |
| `UPLOAD_FOLDER` | Ruta relativa al código de la app, por ejemplo `portfolio-uploads`, si se habilita el FS Bucket descrito abajo. |
| `CC_FS_BUCKET` | Solo al elegir FS Bucket: `/portfolio-uploads:<HOST_DEL_BUCKET>`; Clever monta el bucket en esa carpeta. El directorio debe cumplir las condiciones de montaje del add-on. |

Conexión de URL: si una contraseña contiene `@`, `/`, `:` u otros caracteres reservados, debe codificarse para URI. Preferí las variables MySQL separadas de Clever Cloud para no tener que concatenar la contraseña manualmente.

## Archivos subidos: persistencia

El servicio actual guarda foto, banner, logos, portadas y CV en `UPLOAD_FOLDER` (localmente `instance/uploads`). En una PaaS con infraestructura inmutable, el disco local de una instancia puede desaparecer al reiniciar o desplegar; la base conserva el nombre del archivo y luego la página queda con una imagen rota o un CV ausente. Los archivos personales no deben quedar dentro de Git.

Opciones para decidir antes de cargar archivos reales:

1. **FS Bucket de Clever Cloud (camino de menor cambio):** montar una carpeta persistente y compartida, y apuntar `UPLOAD_FOLDER` allí. El servicio actual trabaja con rutas de filesystem, así que no exige reescribir el CRUD. Tiene latencia/limitaciones de un filesystem de red y debe crearse en la misma región de la app. La configuración sería `CC_FS_BUCKET=/portfolio-uploads:<HOST_DEL_BUCKET>` y `UPLOAD_FOLDER=portfolio-uploads`; obtener `<HOST_DEL_BUCKET>` desde el add-on y no publicar sus credenciales. Esta es la alternativa simple para esta base de código.
2. **Cellar (S3 compatible, preferible para crecimiento):** almacenar objetos remotos por HTTPS. Es desacoplado de las instancias y la recomendación oficial de Clever Cloud para proyectos nuevos, pero exige adaptar `FileStorageService`, las rutas de subida/descarga y la limpieza al SDK/API; no lo implementé en esta etapa.
3. **Guardar contenido binario en MySQL:** evita almacenamiento local efímero, pero mezcla archivos con registros, hace copias/backups más pesados y aumenta tráfico/uso de DB. No lo recomiendo para este portfolio.
4. **Disco persistente de otra PaaS:** válido si el plan ofrece volumen duradero; verificar costo, límites y montaje. En Render el disco persistente requiere plan de pago.

No implementé un backend de almacenamiento externo porque implica cambiar el servicio de archivos y escoger producto/costo. Hasta elegir y montar persistencia, no subir archivos reales en producción.

## Pasos de publicación (Clever Cloud recomendado)

Estos son pasos para que el usuario despliegue. No se ejecutaron desde este entorno.

### 1. Preparar GitHub

Desde PowerShell en la carpeta del proyecto:

```powershell
git status --short
git check-ignore .env
git remote -v
git add .
git commit -m "Documentar y preparar despliegue de Etapa 6"
git push -u origin master
```

Si `git remote -v` no muestra `origin`, agregalo con la URL real de tu repositorio:

```powershell
git remote add origin https://github.com/[USUARIO]/[REPOSITORIO].git
```

Si el repositorio remoto usa otra rama, reemplazá `master` por esa rama. Antes de `git add`, confirmá que `.env`, archivos de `instance/uploads` y credenciales no estén en los cambios; el `.gitignore` los excluye.

### 2. Crear aplicación y base MySQL

1. En Clever Cloud Console, crear una aplicación **Python** y vincular el repositorio/branch de GitHub. El nombre de app, alias e identificadores se dejan como `[COMPLETAR]`.
2. Crear el add-on **MySQL**, elegir región y plan, y vincularlo a la app. Para una demo temporal puede existir DEV gratuito; recordar que es de prueba, compartido y sin backup/SLA. Verificar el plan y el precio antes de activarlo.
3. Confirmar que las variables de conexión (`MYSQL_ADDON_HOST`, `MYSQL_ADDON_PORT`, `MYSQL_ADDON_DB`, `MYSQL_ADDON_USER`, `MYSQL_ADDON_PASSWORD`) aparezcan en el entorno de la app vinculada.
4. No crear la base con `CREATE DATABASE` desde el usuario de aplicación: Clever Cloud administra el add-on y su usuario ya viene creado.

### 3. Configurar entorno de producción

En la consola de la aplicación cargar todas las variables de la tabla anterior, especialmente `FLASK_CONFIG=production`, `SECRET_KEY` aleatoria y `SESSION_COOKIE_SECURE=true`. Seleccionar Python 3.14 y Gunicorn explícitamente. La app configura cookie `HttpOnly`, `SameSite=Lax`, `Secure` en producción; la clave de producción no tiene fallback.

Antes de guardar, configurar el almacenamiento persistente o decidir cargar archivos solo después de montar uno. La raíz del repositorio no debe recibir `.env` ni medios personales.

### 4. Desplegar desde GitHub

1. En la app, verificar que el comando de build instale el archivo de producción `requirements.txt` (Clever Cloud lo instala de forma predeterminada en modo pip).
2. Establecer `CC_PYTHON_MODULE=wsgi:app`, `CC_PYTHON_BACKEND=gunicorn`, `CC_PYTHON_VERSION=3.14`; si hace falta se pueden fijar desde una carpeta vinculada con Clever Tools:

   ```powershell
   clever env set CC_PYTHON_MODULE wsgi:app --app [ALIAS_O_ID_DE_APP]
   clever env set CC_PYTHON_BACKEND gunicorn --app [ALIAS_O_ID_DE_APP]
   clever env set CC_PYTHON_VERSION 3.14 --app [ALIAS_O_ID_DE_APP]
   ```

3. Con integración GitHub, un `git push` a la rama configurada dispara el despliegue. Revisar los logs de build: Gunicorn debe instalarse y arrancar con el objeto `wsgi:app`. Clever Cloud pone NGINX delante del servidor Python. El `Procfile` está para plataformas que lo requieran; en Clever se usa el backend nativo de Python.

   Si en vez de integración GitHub se vinculó el checkout local al remote de Clever Tools, después de cada commit se puede desplegar con `clever deploy` desde esa carpeta. Elegí un único flujo de origen para cada app; no ejecutar `clever deploy` sin haber vinculado previamente ese directorio a la app.

### 5. Ejecutar migraciones y verificar remoto

Instalá/configurá Clever Tools, iniciá sesión, agregá una clave SSH a la cuenta y conectate a la app. En la terminal interactiva de la instancia:

```bash
clever ssh --app [ALIAS_O_ID_DE_APP]
cd "$APP_HOME"
source "$HOME/venv/bin/activate"
flask --app wsgi:app db upgrade
flask --app wsgi:app check-db
```

Para `check-db` remoto sin interacción:

```powershell
clever ssh --app [ALIAS_O_ID_DE_APP] --instance any --app-home --command 'source "$HOME/venv/bin/activate" && flask --app wsgi:app check-db'
```

`create-admin` solicita contraseña por terminal; `clever ssh --command` no reenvía stdin, por lo que se debe abrir shell interactiva y ejecutarlo allí:

```bash
source "$HOME/venv/bin/activate"
flask --app wsgi:app create-admin
```

El prompt oculta la contraseña y exige confirmarla. No poner la contraseña en el comando, variable de entorno, README, log ni historial de terminal. En Clever, SSH requiere una clave pública vinculada a la cuenta. Comandos y opciones pueden cambiar; consultar la [referencia oficial SSH](https://www.clever.cloud/developers/doc/manage/ssh-access/) antes de usar.

### 6. Comprobar la URL final

1. Revisar en Clever Cloud el estado del despliegue y sus logs.
2. Abrir la URL HTTPS asignada por Clever: `[COMPLETAR_URL]`.
3. Confirmar `/`, `/auth/login`, `/health`, descarga `/cv` solo si existe y el mapa solo si se completó ubicación.
4. Ingresar con el administrador, revisar `/admin/`, cerrar sesión y comprobar que las rutas quedan protegidas.
5. Ejecutar `check-db` y conservar la salida de verificación (sin credenciales) en el registro de entrega.
6. Verificar fotos y CV después de reiniciar o desplegar otra vez; esto confirma el almacenamiento persistente elegido.

## Checklist antes de dar por terminado el deploy

- [ ] `.env` está fuera de Git, ignorado, y no hay claves/URI reales en el historial.
- [ ] La rama desplegada no contiene contenido de ejemplo `[PROVISIONAL]`; comprobar la web y la base.
- [ ] `FLASK_CONFIG=production`; debug está apagado.
- [ ] `SECRET_KEY` es aleatoria, privada y distinta de la clave local.
- [ ] HTTPS está activo y `SESSION_COOKIE_SECURE=true`.
- [ ] Contraseña de admin fuerte, creada de forma interactiva; no existe ruta de registro.
- [ ] MySQL/Clever plan, versión, región, backups, precio y límite de conexiones revisados.
- [ ] `flask db upgrade` y `check-db` ejecutados contra la base remota.
- [ ] Ubicación de archivos persistente probada tras un reinicio/despliegue.
- [ ] No se comunica una URL como publicada hasta que la verifiques manualmente.

## Límite de intentos de login

En esta etapa no agregué un rate limiter en memoria: con varios workers/instancias, cada proceso mantiene un contador distinto y el límite se puede evadir reiniciando o cambiar de instancia. Un limitador local por usuario/IP además puede causar bloqueo accidental o DoS de una cuenta. Si se requiere, el límite simple defendible es un contador con expiración en Redis o en otro almacén compartido, con respuesta `429`, ventana definida, registro/observabilidad y política de desbloqueo; eso requeriría una dependencia/servicio y una decisión sobre parámetros. Para esta etapa queda documentado como mejora, sin instalar otra dependencia.

## Verificación que falta

No puedo afirmar que se haya creado la app, que el add-on sea accesible desde la red de Clever, que el plan permita el número de conexiones previsto, que Gunicorn haya terminado su build remoto, ni que la URL pública funcione. El usuario lo verifica ejecutando los pasos 5–6, mirando build/deploy logs y probando la URL. Guardar la salida `[OK]` de `check-db`; no compartir secretos.
