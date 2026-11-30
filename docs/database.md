# Diseño de base de datos

```mermaid
erDiagram
  USERS { int id PK; varchar username UK; varchar password_hash; bool is_active }
  PROFILE { int id PK; varchar full_name; text introduction; varchar photo_filename; varchar cv_filename }
  EXPERIENCES { int id PK; varchar company; varchar position; date start_date; date end_date }
  EDUCATION { int id PK; varchar institution; varchar qualification; date start_date; date end_date; enum status }
  SKILLS { int id PK; varchar name; enum category; smallint level }
  PROJECTS { int id PK; varchar name; text description; date completed_on }
  TECHNOLOGIES { int id PK; varchar name UK; varchar slug UK }
  PROJECT_TECHNOLOGIES { int project_id PK,FK; int technology_id PK,FK }
  SOCIAL_LINKS { int id PK; varchar label; varchar url }
  PROJECTS ||--o{ PROJECT_TECHNOLOGIES : uses
  TECHNOLOGIES ||--o{ PROJECT_TECHNOLOGIES : included
```

`profile` almacena `banner_filename`, foto, CV y `location` (usada para componer el mapa); `education.institution_logo_filename` permite mostrar el logo educativo. Es singleton a nivel de aplicación: todo código que necesite el registro llama `Profile.get_or_create()`, que retorna el primer perfil existente y solo crea el perfil con ID 1 cuando la tabla está vacía. No se usa un CHECK sobre el ID, porque MariaDB 10.11 no permite referenciar una columna AUTO_INCREMENT en esa restricción. La tabla intermedia usa clave primaria compuesta y borrado en cascada desde cualquiera de sus dos entidades.

MariaDB 10.11 y MySQL 8.0.16+ admiten los CHECK restantes (`level` de 0 a 100 y fechas de fin no anteriores al inicio); ambos admiten ENUM nativo para categoría y estado. MySQL anterior a 8.0.16 aceptaba la sintaxis CHECK pero no la aplicaba, por eso `check-db` exige 8.0.16 o posterior. Aunque SQLite almacena estos ENUM como texto y MariaDB/MySQL usan ENUM nativo, los modelos tienen `validate_strings=True` para rechazar en SQLAlchemy categorías/estados inválidos también durante pruebas. Las validaciones de formularios/backend siguen siendo necesarias para mensajes claros. `DateTime(timezone=True)` se almacena como DATETIME sin zona en MySQL/MariaDB; normalizar a UTC en la aplicación si luego se guardan timestamps con hora.

## Diagnóstico local

Con `.env` apuntando a la base real, desde la raíz del proyecto ejecutá:

```powershell
flask --app run.py db upgrade
flask --app run.py check-db
```

`check-db` es de solo lectura. Comprueba `SELECT 1`, versión (MariaDB 10.11+ o MySQL 8.0.16+), tablas del modelo, claves foráneas, InnoDB y que la revisión actual coincida con el head Alembic. Si una comprobación falla, imprime su excepción concreta; `flask --app run.py check-db --verbose` agrega el traceback. Si se ejecuta sobre SQLite, el motor InnoDB figura como no aplicable; ese resultado no valida el servidor MariaDB.
