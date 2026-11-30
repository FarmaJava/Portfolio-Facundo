# Arquitectura de backend y POO

La aplicación se crea con `create_app`, inicializa extensiones y registra blueprints independientes para acceso público, autenticación y administración. Modelos, formularios y servicios quedan separados.

## Cuatro pilares de POO

- **Encapsulamiento:** `User._password_hash` solo se escribe mediante `set_password()`; `Profile.get_or_create()` controla el acceso al perfil único y `FileStorageService` limita el almacenamiento a las carpetas habilitadas.
- **Abstracción:** `BaseCrudService` es una clase abstracta con contratos `get_record()` y `create_record()`; `TimestampedEntity` concentra los campos de auditoría comunes.
- **Herencia:** `ModelCrudService`, `ProfileCrudService`, `ProjectCrudService`, `TechnologyCrudService` y `SkillCrudService` extienden el CRUD común; los modelos concretos heredan `TimestampedEntity`.
- **Polimorfismo:** el CRUD común invoca `apply_extra_fields()` y proyecto, tecnología y habilidad aplican reglas propias. Cada modelo también implementa `display_label()` con su información específica.

`FileStorageService` concentra las reglas de almacenamiento para evitar que rutas administrativas manipulen archivos directamente.
