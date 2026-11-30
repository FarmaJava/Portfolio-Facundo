# Arquitectura de backend y POO

La aplicación se crea con `create_app`, inicializa extensiones y registra blueprints independientes para acceso público, autenticación y administración. Modelos, formularios y servicios quedan separados.

## Cuatro pilares de POO

- **Encapsulamiento:** `User._password_hash` no es un campo de entrada pública; `set_password` impone una longitud mínima y guarda únicamente el hash, mientras `check_password` compara de forma segura.
- **Abstracción:** `TimestampedEntity` concentra fechas de auditoría y define `display_label()` como contrato para las entidades.
- **Herencia:** `Profile`, `Project`, `Skill`, etc. heredan el comportamiento común de `TimestampedEntity`; `User` también hereda el comportamiento de sesión de `UserMixin`.
- **Polimorfismo:** cada modelo implementa `display_label()` con sus datos particulares; cualquier servicio puede llamar el mismo método en entidades distintas sin conocer su estructura concreta.

`FileStorageService` concentra las reglas de almacenamiento para evitar que rutas administrativas manipulen archivos directamente.
