# Exportar la documentación a PDF

Opción gratuita y sencilla: [Obsidian](https://obsidian.md/), que renderiza Markdown, Mermaid e imágenes SVG locales.

1. Instalar Obsidian desde su web oficial (uso local gratuito).
2. Abrir la carpeta del proyecto como vault o copiar `docs/` a un vault.
3. Abrir `documentacion-tecnica.md`; comprobar que las imágenes `diagrams/*.svg` se vean.
4. Completar los campos `[COMPLETAR]` y reemplazar cada `[CAPTURA ...]` por una captura propia. No dejar marcadores sin revisar.
5. Usar la paleta de comandos de Obsidian y elegir **Export to PDF** (o **Export to PDF…**, según la versión).
6. Revisar saltos de página, diagramas y enlaces. Guardar en la carpeta solicitada por la materia, no dentro de una ruta que se suba accidentalmente si contiene información personal.

También se puede exportar `despliegue.md` o `diagramas.md` por separado. Para un único PDF final, incorporar su contenido al documento principal o exportar las secciones por separado y unirlas con una herramienta PDF gratuita confiable.

Los cuatro diagramas SVG son imágenes vectoriales; Mermaid también queda como texto fuente editable.
