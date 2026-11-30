# Etapa 3 — portfolio público

La ruta `/` carga las entidades con `PortfolioPageService` y las presenta con Jinja2. `selectinload` precarga tecnologías para los proyectos y evita consultas por tarjeta. El servicio ordena el contenido y filtra enlaces externos, aceptando únicamente `http` y `https`. Las plantillas escapan automáticamente los valores y no usan `safe`.

## Modelo y migración

La revisión aplicada originalmente no tenía `profile.banner_filename` ni `education.institution_logo_filename`. La nueva migración `a02661f96168` añade ambas columnas sin editar la migración inicial. `profile.location` ya sirve como consulta del iframe; no se agregó otra columna para el mapa.

Aplicación: `flask --app run.py db upgrade`. Para revisar la nueva migración en una base ya actualizada, el comando es seguro e idempotente con Alembic.

## Datos de muestra

`flask --app run.py seed-demo` agrega registros rotulados `[PROVISIONAL]`. Se niega a reemplazar un perfil con contenido. `flask --app run.py clear-demo` elimina filas que conservan esa marca y vacía el perfil si conserva el nombre centinela. Los datos de muestra no representan información personal.

## Recursos visuales

- Google Fonts: enlace a DM Sans y Space Grotesk en `templates/public/base.html`.
- Font Awesome: hoja CDN en ese mismo archivo; elementos de icono repartidos en los partials.
- Favicon SVG: `static/favicon/favicon.svg`.
- Interfaz y responsive: `static/css/portfolio.css`; móvil hasta 767 px, tablet entre 768 y 1023 px y escritorio desde 1024 px.
- Animaciones: `.reveal` y `.reveal.is-visible` para entrada al scroll; `.project-card:hover`, `.education-card:hover` y `.timeline-card:hover` para elevación; `.skill-ring`/`@keyframes ring-in` y `.portrait-orbit`/`@keyframes orbit-pulse`. Hay alternativa de movimiento reducido.
- Menú y aparición al desplazarse: `static/js/portfolio.js`.
- Mapa: iframe en `templates/public/partials/contact.html`, solo cuando `profile.location` tiene valor.
- CV: `/cv` sirve descarga adjunta; `/uploads/<path>` expone solo imágenes en carpetas permitidas.
