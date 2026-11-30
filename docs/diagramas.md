# Diagramas del sistema

Cada diagrama está incluido como fuente Mermaid para edición y como SVG para insertar en el PDF. Los SVG son archivos imagen vectoriales, se imprimen nítidos y no requieren servicios externos.

## ERD (entidades y cardinalidad)

![Diagrama ERD](diagrams/erd.svg)

```mermaid
erDiagram
    PROFILE {
      int id PK
      string full_name
      string headline
      text introduction
      string location
      string banner_filename
      string photo_filename
      string cv_filename
    }
    USERS {
      int id PK
      string username UK
      string password_hash
      boolean is_active
    }
    EXPERIENCES {
      int id PK
      string company
      string position
      date start_date
      date end_date
    }
    EDUCATION {
      int id PK
      string institution
      string qualification
      string status
    }
    SKILLS {
      int id PK
      string name
      string category
      string group_name
      int level
    }
    PROJECTS {
      int id PK
      string name
      date completed_on
    }
    TECHNOLOGIES {
      int id PK
      string name UK
      string slug UK
    }
    PROJECT_TECHNOLOGIES {
      int project_id PK, FK
      int technology_id PK, FK
    }
    SOCIAL_LINKS {
      int id PK
      string label
      string url
      string icon
    }
    PROJECTS ||--o{ PROJECT_TECHNOLOGIES : project_id
    TECHNOLOGIES ||--o{ PROJECT_TECHNOLOGIES : technology_id
```

La cardinalidad proyectos–tecnologías es muchos a muchos, implementada mediante `project_technologies`. El perfil es único por regla de aplicación (`Profile.get_or_create()`), no mediante un `CHECK` sobre la PK.

## Modelo relacional y claves

![Modelo relacional](diagrams/relational-schema.svg)

```mermaid
flowchart LR
  USERS[users<br/>PK id<br/>UK username]
  PROFILE[profile<br/>PK id<br/>1 perfil administrado por aplicación]
  EXPERIENCES[experiences<br/>PK id]
  EDUCATION[education<br/>PK id]
  SKILLS[skills<br/>PK id<br/>UK name + category]
  PROJECTS[projects<br/>PK id]
  TECHNOLOGIES[technologies<br/>PK id<br/>UK name, slug]
  PT[project_technologies<br/>PK/FK project_id<br/>PK/FK technology_id]
  SOCIAL[social_links<br/>PK id]
  PROJECTS -->|FK CASCADE| PT
  TECHNOLOGIES -->|FK CASCADE| PT
```

## Arquitectura

![Arquitectura](diagrams/architecture.svg)

```mermaid
flowchart LR
  B[Navegador<br/>Jinja2 + CSS + JS] -->|HTTP / formularios CSRF| F[Flask<br/>Application Factory]
  F --> R[Blueprints<br/>public / auth / admin]
  R --> S[Servicios<br/>Portfolio / CRUD / archivos]
  S --> M[SQLAlchemy ORM<br/>Modelos + relaciones]
  M -->|PyMySQL / UTF-8| DB[(MariaDB 10.11<br/>o MySQL compatible)]
  S --> FS[(UPLOAD_FOLDER<br/>local o almacenamiento persistente)]
  F --> T[Templates Jinja2<br/>public / admin]
  T --> B
```

## Flujo de edición desde un modal

![Flujo del modal](diagrams/modal-edit-flow.svg)

```mermaid
sequenceDiagram
  actor A as Administrador
  participant N as Navegador
  participant F as Flask admin blueprint
  participant V as Formulario/validación
  participant S as Servicio CRUD
  participant D as SQLAlchemy + MariaDB
  A->>N: Clic en lápiz de experiencia
  N->>F: GET fragmento de formulario
  F-->>N: Modal con formulario y CSRF
  A->>N: Editar y guardar
  N->>F: POST con token CSRF
  F->>V: Validar tipos, longitudes y fechas
  alt Datos válidos
    V->>S: Guardar cambios
    S->>D: UPDATE + commit
    D-->>S: Confirmación
    S-->>F: Registro actualizado
    F-->>N: Redirect a / + flash de éxito
  else Datos inválidos
    V-->>F: Errores del formulario
    F-->>N: Modal reabierto con errores
  end
```
