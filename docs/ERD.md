# Modelo relacional

PK = clave primaria; FK = clave foránea; UK = único.

- users(id PK, username UK, password_hash, is_active, created_at, updated_at)
- profile(id PK, full_name, headline, introduction, about, location, banner_filename, photo_filename, cv_filename, created_at, updated_at)
- experiences(id PK, company, position, description, activities, start_date, end_date, sort_order, created_at, updated_at)
- education(id PK, institution, institution_logo_filename, qualification, description, start_date, end_date, status, sort_order, created_at, updated_at)
- skills(id PK, name, category, group_name NULL, level, sort_order, UNIQUE(name, category), created_at, updated_at)
- projects(id PK, name, description, image_filename, completed_on, repository_url, demo_url, sort_order, created_at, updated_at)
- technologies(id PK, name UK, slug UK, created_at, updated_at)
- project_technologies(project_id PK/FK -> projects.id ON DELETE CASCADE, technology_id PK/FK -> technologies.id ON DELETE CASCADE)
- social_links(id PK, label, url, icon, sort_order, created_at, updated_at)

Las relaciones de proyecto y tecnología son muchos a muchos. `profile` se mantiene singleton por `Profile.get_or_create()` a nivel de aplicación; el ID 1 se asigna al crear el registro vacío. No tiene CHECK sobre su clave AUTO_INCREMENT. `skills.group_name` se agrega con la revisión `b91d48e2f6ac` (nullable, VARCHAR(100)). Los CHECK restantes son comparaciones sobre nivel y fechas, compatibles con MariaDB 10.11 y MySQL 8. SQLite sirve para las pruebas, pero no replica los tipos ENUM nativos, collations ni enforcement de longitudes de MySQL/MariaDB. Los Enum activan validación en SQLAlchemy; los formularios deben validar longitudes, y hay que revisar collation si se requiere que unicidad/capitalización sea idéntica. Verificá migraciones también en el motor final.
