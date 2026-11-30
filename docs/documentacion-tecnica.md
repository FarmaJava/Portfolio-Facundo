# Documentación técnica — Portfolio Full Stack

> Documento preparado para revisión y exportación a PDF. Completar los campos señalados antes de entregar. No se inventan datos personales, fecha ni URL de publicación.

## Portada

- Proyecto: Portfolio web full stack
- Autor/a: **[COMPLETAR]**
- Institución/materia/docente: **[COMPLETAR]**
- Fecha de entrega: **[COMPLETAR]**
- URL pública: **[COMPLETAR cuando exista; actualmente no publicado]**

**[CAPTURA 1: portada pública en escritorio]**

## 1. Introducción

Este proyecto es una aplicación web de portfolio construida con Flask. Presenta información profesional desde una base de datos relacional y permite a una persona administradora mantener el contenido privado mediante un panel y formularios de edición modal. Se priorizaron una estructura modular, validación de servidor, protección de rutas y compatibilidad con MariaDB 10.11/MySQL.

## 2. Objetivos

- Mostrar perfil, experiencias, formación, habilidades, proyectos y contactos en una página pública.
- Administrar esos datos sin editar manualmente plantillas ni insertar registros en SQL.
- Proteger la administración mediante login, CSRF y hash de contraseñas.
- Mantener datos estructurados en MySQL/MariaDB y archivos validados fuera de la carpeta pública de ejecución.
- Probar flujos principales y dejar instrucciones reproducibles de instalación y despliegue.

## 3. Descripción general

El visitante solicita `/`; Flask consulta la base por medio de `PortfolioPageService` y renderiza plantillas Jinja2. El administrador inicia sesión en `/auth/login`, abre `/admin` o usa controles de edición que solo se generan para una sesión autenticada. Los cambios pasan por Flask-WTF, rutas protegidas y servicios CRUD. El contenido se confirma mediante transacciones SQLAlchemy.

**[CAPTURA 2: página pública en móvil]**

**[CAPTURA 3: formulario o listado del panel administrativo]**

**[CAPTURA 4: modal de edición con sesión activa]**

## 4. Planificación por etapas

1. **Planificación:** analizar la consigna, delimitar secciones y definir arquitectura/diseño.
2. **Backend y base de datos:** factory, modelos, migraciones, autenticación administrativa y servicios base.
3. **Frontend público:** secciones públicas Jinja, estilos responsive, recursos gráficos y estados vacíos.
4. **Administración:** 4A panel y CRUD; 4B controles de edición desde la portada mediante modales.
5. **Pruebas y correcciones:** auditoría de rutas, CSRF, uploads, diagnóstico de DB, compatibilidad y pruebas automatizadas.
6. **Documentación y despliegue:** manual técnico, diagramas, WSGI/Gunicorn, variables y procedimiento para alojar. El despliegue real queda pendiente del autor.

## 5. Organización del proyecto

```text
app/
  forms/       Formularios WTForms y validaciones de entrada
  models/      Entidades SQLAlchemy y relaciones
  routes/      Blueprints públicos, auth y admin
  services/    Consultas de portada, CRUD, archivos y check-db
  templates/   Vistas públicas, administrativas, login y errores
  static/      CSS, JavaScript y favicon
migrations/    Revisiones versionadas de Alembic
tests/         Pruebas pytest
docs/          Guías y diagramas
config.py      Variables y configuración
run.py         Entrada de desarrollo/Flask CLI
wsgi.py        Aplicación WSGI para producción
Procfile       Comando Gunicorn para proveedores que lo leen
```

## 6. Tecnologías

| Área | Tecnología | Uso |
| --- | --- | --- |
| Backend | Python 3.14, Flask | Factory, solicitudes, blueprints, CLI, sesiones. |
| Plantillas | Jinja2 | HTML renderizado con escape por defecto. |
| Base relacional | MariaDB 10.11 local; MySQL/Percona compatible en hosting | Persistencia de entidades y relaciones. |
| ORM y migraciones | Flask-SQLAlchemy, SQLAlchemy, Flask-Migrate/Alembic, PyMySQL | Consultas, transacciones y cambios de esquema. |
| Formularios/seguridad | Flask-WTF, WTForms, Flask-Login, Werkzeug Security | CSRF, validación de formularios, sesión y hash. |
| Archivos | Pillow, pypdf | Optimización/verificación de imágenes y validación de PDF. |
| Frontend | HTML/CSS propio/JavaScript nativo | Portada, panel responsive y modales accesibles. |
| Servidor de producción | Gunicorn WSGI | Servir `wsgi:app` detrás del proxy del proveedor. |
| Pruebas | pytest y SQLite en memoria | Pruebas automatizadas aisladas de la base real. |

## 7. Arquitectura

![Arquitectura](diagrams/architecture.svg)

La factory en `app/__init__.py` selecciona configuración, inicializa extensiones, importa modelos, registra blueprints y errores, y registra comandos CLI. El blueprint enruta la solicitud; formularios validan datos; servicios coordinan consultas/archivos; los modelos representan tablas; SQLAlchemy envía SQL mediante PyMySQL.

## 8. Diseño de base de datos

### 8.1 ERD

![ERD](diagrams/erd.svg)

### 8.2 Modelo relacional

![Modelo relacional](diagrams/relational-schema.svg)

Tablas: `users`, `profile`, `experiences`, `education`, `skills`, `projects`, `technologies`, `project_technologies`, `social_links`. Cada tabla principal tiene PK entera; los nombres/login y las claves naturales indicadas tienen restricciones únicas. `project_technologies` usa PK compuesta por las dos FK y `ON DELETE CASCADE` en ambas relaciones. Al eliminar un proyecto se quitan las filas puente; no se borra una tecnología usada por otros proyectos.

El portfolio administra un perfil principal. `Profile.get_or_create()` centraliza la obtención/creación del primer registro; no se usa una restricción CHECK sobre una columna `AUTO_INCREMENT`, porque MariaDB no admite esa combinación. La unicidad es una regla de servicio/aplicación, por lo que las escrituras deben pasar por esa API.

### 8.3 Diseño físico y compatibilidad

Las columnas usan `VARCHAR` con longitudes explícitas, `TEXT` para texto largo, `DATE` para fechas, `ENUM` para categorías/estado controlados y `SMALLINT` para porcentaje de habilidad (0–100). Fechas y porcentaje tienen validaciones/restricciones. La relación puente usa InnoDB y claves foráneas. En producción se usa `utf8mb4`; no se usan tipos, funciones ni sintaxis exclusivos de SQLite.

Las migraciones vigentes son `6cd752544939`, `a02661f96168` y `b91d48e2f6ac`. No se creó una migración en la Etapa 6. Ver [docs/database.md](database.md) para más detalle y aplicar migraciones nuevas solo luego de revisarlas.

## 9. Explicación del backend

- `app/models/portfolio.py` define perfil, experiencia, formación, habilidad, proyecto, tecnología, tabla puente y enlaces.
- `app/models/user.py` encapsula el hash de contraseña detrás de `set_password()` y `check_password()`.
- `app/forms/` centraliza tipos/validators; el token CSRF se valida en formularios POST.
- `app/routes/public.py` renderiza `/`, sirve imágenes permitidas y descarga el CV solo mediante la ruta validada.
- `app/routes/auth.py` gestiona login/logout y verifica el destino `next` para aceptar únicamente rutas del mismo host.
- `app/routes/admin/` contiene el panel y edición modal; el blueprint protege sus rutas.
- `app/services/portfolio_page.py` obtiene y organiza los datos de lectura de la portada.
- `app/services/admin_crud.py` comparte operaciones CRUD con especializaciones para recursos con reglas propias.
- `app/services/files.py` valida tamaño, extensión y contenido real; asigna nombre aleatorio, optimiza imagen y asegura rutas al borrar.
- `app/cli.py` registra `create-admin`, `seed-demo` y `clear-demo`; `app/services/database_check.py` verifica conexión/esquema/migración.

## 10. Explicación del frontend

La vista pública está en `app/templates/public/`: `base.html` contiene estructura general y `partials/` separa header, hero, acerca, experiencia, educación, habilidades, proyectos, contacto y footer. Jinja escapa los valores dinámicos; no se usa `|safe` con datos editables. La consulta viene del servicio de portada, no de textos personales insertados en la plantilla. Si no hay contenido, cada sección presenta un estado vacío explicativo.

El diseño oscuro se define en `app/static/css/portfolio.css`, con variables CSS y media queries. El panel tiene CSS/JS separados (`admin.css`, `admin.js`). La edición pública agrega el JavaScript `editor-modal.js` condicionalmente solo cuando la sesión está autenticada.

## 11. Seguridad

- No hay registro público; el primer administrador se crea por CLI.
- Werkzeug genera hash de contraseña; el campo de hash no expone el texto original.
- Flask-Login protege sesiones y rutas administrativas.
- Flask-WTF valida CSRF en formularios, incluidas operaciones POST.
- Los campos se validan en el servidor, incluidos longitudes, categorías, fechas y URLs permitidas.
- `next` se limita al mismo host para bloquear redirecciones externas.
- Cookies: HttpOnly y SameSite=Lax; Secure se habilita en producción HTTPS.
- `ProductionConfig` exige `SECRET_KEY`, DB y cookie Secure; debug queda apagado.
- Archivos aceptados se validan por formato real, tamaño y tipo; nombres aleatorios; ejecución no servida desde `static`; CV solo se entrega como PDF adjunto desde una carpeta autorizada.
- Las variables privadas viven fuera del repo. Antes de publicar, verificar también historial Git y archivos subidos.

## 12. Implementación de POO (los cuatro pilares)

| Pilar | Ejemplo real | Defensa oral |
| --- | --- | --- |
| Encapsulamiento | `User._password_hash`, `set_password()`/`check_password()` y `Profile.get_or_create()` centralizan reglas internas. | “No manipulo el hash ni creo el perfil desde cualquier ruta; uso métodos que controlan la operación.” |
| Abstracción | `BaseCrudService` expone `save`, `delete`, `list_records` y define operaciones abstractas para resolver/crear recursos. | “El controlador usa operaciones de alto nivel sin conocer cómo cada modelo obtiene o crea el registro.” |
| Herencia | `ModelCrudService` y servicios especializados heredan el flujo compartido de `BaseCrudService`. | “Los recursos comunes reutilizan una implementación base y las excepciones heredan el comportamiento necesario.” |
| Polimorfismo | `ProjectCrudService.apply_extra_fields()` reemplaza el hook común para sincronizar tecnologías; otros servicios tienen reglas particulares. | “El mismo servicio base llama al mismo método; la clase concreta resuelve su parte de otra forma.” |

No se agregaron clases decorativas: cada clase modela datos o aporta una responsabilidad reutilizable.

## 13. Funcionalidades implementadas

- Portfolio público renderizado desde la base, con mapa condicional y descarga condicional del CV.
- Login/logout administrativo sin registro.
- Panel CRUD de perfil, experiencia, educación, habilidades, proyectos, tecnologías y redes.
- Edición modal en la vista pública para el administrador autenticado.
- Relación de tecnologías muchos a muchos.
- Gestión validada de foto, banner, logos, portadas y CV.
- Datos demo marcados `[PROVISIONAL]`, fáciles de borrar.
- Diagnóstico CLI `check-db`, errores amigables y pruebas automatizadas documentadas en el repositorio.

## 14. Instalación y ejecución

Seguir [README.md](../README.md): instalar Python 3.14 y dependencias de desarrollo; crear `.env`; configurar MariaDB con `utf8mb4`; ejecutar `flask --app run.py db upgrade`, `check-db` y `create-admin`; iniciar con `flask --app run.py run --debug` solo en local. La guía completa de hosting es [docs/despliegue.md](despliegue.md).

## 15. Ubicación de requisitos de la consigna

| Requisito visible | Ubicación |
| --- | --- |
| Iframe del mapa | `app/templates/public/partials/contact.html`; URL creada por `PortfolioPageService` a partir de ubicación y solo se presenta si existe. |
| Iconos | Font Awesome en `app/templates/public/` y `app/templates/admin/base.html`; redes usan su campo icon validado/renderizado como texto de clase, sin permitir HTML. |
| Tipografías | Google Fonts en `app/templates/public/base.html` y `app/templates/admin/base.html`. |
| Favicon | Archivo real `app/static/favicon/favicon.svg`, enlazado desde la base pública y admin. |
| Animación/progreso | `app/static/css/portfolio.css`: transición hover de `.project-card:hover` y animación `ring-in` en `.skill-ring`; entrada al scroll para `.reveal` se activa desde `app/static/js/portfolio.js`. |
| Responsive | `app/static/css/portfolio.css`: breakpoints 1023px (tablet) y 767px (mobile); `admin.css`: 1180px y 767px; sidebar admin se pliega en mobile. |
| CV | `app/routes/public.py` (`/cv`), formularios/servicio admin, almacenamiento privado en purpose `cv`; mostrar/subir solo cuando hay archivo válido. |
| Login/Logout | `app/routes/auth.py`, `app/forms/auth.py`, `app/templates/auth/login.html`; Logout es POST con CSRF. |
| Modales de edición | `app/static/js/editor-modal.js`, fragmentos en `app/templates/admin/modal_form.html` y `modal_delete.html`; se emiten solo para sesión activa. |
| Consentimiento/CSRF | Formularios Flask-WTF en templates de login/admin/modal; `csrf` inicializado en factory. |

**[CAPTURA 5: iframe del mapa con ubicación cargada]**

**[CAPTURA 6: estado vacío del portfolio sin datos]**

**[CAPTURA 7: formulario de login]**

**[CAPTURA 8: muestra responsive tablet y escritorio]**

## 16. Limitaciones y mejoras futuras

- No está publicado y no tiene una URL final verificada.
- La persistencia remota para archivos subidos requiere elegir y configurar FS Bucket/Cellar; no cargar medios reales en disco efímero.
- No hay rate limiter compartido para login. Para producción con varias instancias, usar un contador compartido con expiración (por ejemplo Redis) y política de bloqueo medible.
- La base desplegada en Clever Cloud es MySQL/Percona y no MariaDB; ejecutar `check-db` remoto y revisar diferencias/versiones reales.
- Integrar almacenamiento S3/Cellar, backups/restauración ensayados, monitoreo y política de rotación de secretos.
- Completar los marcadores de portada, autor, institución, capturas y URL solo con datos reales.

## 17. Preguntas posibles de defensa

**¿Por qué elegiste MySQL/MariaDB en vez de guardar todo en texto?** Porque entidades relacionadas y restricciones de integridad requieren un modelo relacional consultable.

**¿Cómo relacionás proyectos con tecnologías?** Con una relación N:M y `project_technologies`, cuya PK compuesta impide duplicar una pareja.

**¿Cómo evitás que otro visitante edite el portfolio?** Las rutas admin exigen login; controles y modal ni se renderizan para visitantes; POST exige CSRF.

**¿Por qué no guardar la contraseña en claro?** El usuario guarda un hash de Werkzeug, comprobado por `check_password_hash`; no se recupera el texto original.

**¿Qué se pierde al borrar una instancia de hosting?** Los datos en su filesystem efímero; los uploads deben ir a un bucket/disco persistente externo.

**¿Cómo se ejecutan cambios SQL de forma repetible?** Flask-Migrate/Alembic versiona esquema y `flask db upgrade` aplica revisiones pendientes.

**¿Qué diferencia hay entre `run.py` y `wsgi.py`?** `run.py` sirve para CLI/servidor local; `wsgi.py` expone la aplicación para Gunicorn.

**¿Está publicado?** No. La documentación prepara el despliegue; el autor debe crear recursos, aplicar migraciones y confirmar URL.

**¿Por qué no usar GitHub Pages para alojar la app?** Pages entrega archivos estáticos; esta aplicación necesita ejecutar Flask y conectarse con una base SQL. El repositorio sí puede alojar el código mientras una plataforma Python ejecuta el servidor.

**¿Qué hace WSGI?** Es la interfaz entre la aplicación Flask y un servidor web Python como Gunicorn.

**¿Por qué hay que configurar el pool de conexiones?** Cada worker puede abrir conexiones SQL. Un pool pequeño y sin overflow mantiene acotadas las conexiones del add-on; si se agregan workers/instancias se multiplica el máximo.

**¿Dónde quedan fotos y PDF después de un deploy?** En el estado actual se guardan en una carpeta configurada; para producción debe ser FS Bucket/Cellar u otro volumen persistente porque el disco local de una instancia se reemplaza.

**¿Qué comandos corren al preparar la base de producción?** `flask --app wsgi:app db upgrade`, luego `create-admin` de forma interactiva y `check-db` para diagnosticar conexión, estructura y estado de migraciones.
