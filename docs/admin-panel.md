# Etapa 4A — panel de administración

## Diseño

Las rutas viven en `app/routes/admin/`. El `before_request` de ese blueprint comprueba la sesión antes de cada ruta; después valida CSRF en las peticiones administrativas autenticadas. El panel usa base, CSS y JavaScript propios. Los formularios comparten una plantilla y la lista CRUD usa una tabla común.

## CRUD y servicios

`BaseCrudService` define el contrato de lectura y creación. `ModelCrudService` implementa el patrón general. `ProfileCrudService` obtiene el singleton mediante `Profile.get_or_create()`. `ProjectCrudService` sustituye el hook polimórfico para sincronizar la relación muchos-a-muchos y crear una tecnología nueva. `TechnologyCrudService` impide borrar una tecnología en uso.

Al guardar, el servicio valida y persiste uploads, hace commit, y solo después borra el archivo sustituido. Si falla la transacción, revierte y elimina los archivos nuevos. Al eliminar un registro, limpia el archivo asociado después de confirmar la eliminación. Las relaciones `project_technologies` se limpian por la relación ORM; las tecnologías se conservan.

## Pilares de POO

- **Encapsulamiento:** `Profile.get_or_create()` mantiene el acceso al perfil único; `User` encapsula el hash de contraseña; `FileStorageService` controla validación/rutas de archivos.
- **Abstracción:** `BaseCrudService` fija las operaciones esenciales sin atarlas a una tabla concreta.
- **Herencia:** `ModelCrudService` extiende la base, y servicios de perfil/proyectos/tecnologías heredan el comportamiento común.
- **Polimorfismo:** el guardado invoca `apply_extra_fields()`; `ProjectCrudService` procesa tecnologías M:N y `TechnologyCrudService` calcula un slug o bloquea borrados en uso. Las rutas llaman el mismo contrato CRUD.

## Idiomas

Una sección de idiomas es simple de sumar, pero conviene mantenerla como entidad `languages` (nombre, nivel, orden) en vez de ampliar el ENUM hard/soft. Requeriría una migración corta, formulario/listado reutilizable y un partial público.

## Migraciones

La revisión `b91d48e2f6ac` agrega `skills.group_name VARCHAR(100) NULL` sobre `a02661f96168`. No altera revisiones anteriores. En la base MariaDB que ya tiene ambas revisiones anteriores, correr `flask --app run.py db upgrade`.
