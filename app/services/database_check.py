"""Read-only database diagnostics for the configured Flask SQLAlchemy engine."""
from pathlib import Path
import re
import traceback

from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from flask import current_app
from sqlalchemy import bindparam, inspect, text

from ..extensions import db


def _text(value):
    """Normalize driver values, which can be strings or bytes depending on driver."""
    if value is None:
        return ''
    if isinstance(value, bytes):
        return value.decode('utf-8', errors='replace').strip()
    return str(value).strip()


def _key(value):
    return _text(value).casefold()


def _run_one(results, label, check, verbose=False):
    """Run and report one independent check without suppressing its cause."""
    try:
        passed, detail = check()
        results.append((label, passed, detail))
    except Exception as exc:
        detail = f'{type(exc).__name__}: {exc}' or type(exc).__name__
        if verbose:
            detail += '\n' + traceback.format_exc()
        results.append((label, False, detail))


def _table_engine_map(rows):
    """Read information_schema results supplied as tuples, SQLAlchemy Rows, or mappings."""
    engine_map = {}
    for row in rows:
        if hasattr(row, '_mapping'):
            values = row._mapping
            table_name = values.get('TABLE_NAME', values.get('table_name'))
            engine_name = values.get('ENGINE', values.get('engine'))
        elif isinstance(row, dict):
            table_name = row.get('TABLE_NAME', row.get('table_name'))
            engine_name = row.get('ENGINE', row.get('engine'))
        else:
            table_name, engine_name = row[0], row[1]
        engine_map[_key(table_name)] = _text(engine_name).upper() or None
    return engine_map


def _foreign_key_set(metadata, inspector, expected_tables, actual_by_key):
    expected = set()
    actual = set()
    for table in metadata.tables.values():
        for foreign_key in table.foreign_keys:
            expected.add((_key(table.name), _key(foreign_key.parent.name),
                          _key(foreign_key.column.table.name), _key(foreign_key.column.name),
                          _key(foreign_key.ondelete)))

    for expected_table in sorted(expected_tables):
        actual_table = actual_by_key.get(_key(expected_table))
        if actual_table is None:
            continue
        for foreign_key in inspector.get_foreign_keys(actual_table):
            referred_table = foreign_key.get('referred_table')
            local_columns = foreign_key.get('constrained_columns') or []
            remote_columns = foreign_key.get('referred_columns') or []
            options = foreign_key.get('options') or {}
            ondelete = options.get('ondelete')
            for local_column, remote_column in zip(local_columns, remote_columns):
                actual.add((_key(actual_table), _key(local_column), _key(referred_table),
                            _key(remote_column), _key(ondelete)))
    return expected, actual


def run_database_checks(verbose=False):
    """Return independent checks as (label, passed-or-None, details) tuples."""
    results = []
    try:
        engine = db.engine
        connection = engine.connect()
    except Exception as exc:
        detail = f'{type(exc).__name__}: {exc}' or type(exc).__name__
        if verbose:
            detail += '\n' + traceback.format_exc()
        results.append(('Conexión', False, detail))
        for label in ('Motor y versión', 'Tablas del modelo', 'Claves foráneas', 'Motor InnoDB', 'Migración Alembic'):
            results.append((label, False, 'No se pudo comprobar porque no se abrió la conexión.'))
        return results

    with connection:
        _run_one(results, 'Conexión', lambda: (
            (connection.execute(text('SELECT 1')).scalar_one() == 1,
             f'{engine.dialect.name}: SELECT 1 respondió correctamente')
        ), verbose)

        def check_version():
            if engine.dialect.name == 'mysql':
                raw_version = connection.execute(text('SELECT VERSION()')).scalar_one()
                version = _text(raw_version)
                if 'mariadb' in version.lower():
                    versions = re.findall(r'(\d+)\.(\d+)\.(\d+)', version)
                    version_tuple = tuple(map(int, versions[-1])) if versions else (0, 0, 0)
                    supported = version_tuple >= (10, 11, 0)
                    return supported, f'{version} (MariaDB 10.11+ requerido)'
                match = re.match(r'(\d+)\.(\d+)\.(\d+)', version)
                version_tuple = tuple(map(int, match.groups())) if match else (0, 0, 0)
                supported = version_tuple >= (8, 0, 16)
                return supported, f'{version} (MySQL 8.0.16+ requerido para CHECK aplicado)'
            if engine.dialect.name == 'sqlite':
                version = _text(connection.execute(text('SELECT sqlite_version()')).scalar_one())
                return True, f'SQLite {version} (pruebas; no verifica MariaDB)'
            return False, f'Dialecto no contemplado: {engine.dialect.name}'

        _run_one(results, 'Motor y versión', check_version, verbose)

        expected_tables = set(db.metadata.tables)

        def check_tables():
            actual_names = inspect(connection).get_table_names()
            actual_by_key = {_key(name): _text(name) for name in actual_names}
            missing = sorted(name for name in expected_tables if _key(name) not in actual_by_key)
            if missing:
                return False, 'Faltan: ' + ', '.join(missing)
            return True, 'Todas las tablas están presentes'

        _run_one(results, 'Tablas del modelo', check_tables, verbose)

        def check_foreign_keys():
            inspector = inspect(connection)
            actual_names = inspector.get_table_names()
            actual_by_key = {_key(name): _text(name) for name in actual_names}
            expected, actual = _foreign_key_set(db.metadata, inspector, expected_tables, actual_by_key)
            missing = sorted(expected - actual)
            if missing:
                return False, f'Faltan {len(missing)} clave(s) foránea(s) o regla(s) ON DELETE: {missing}'
            return True, 'Todas las claves foráneas y reglas ON DELETE del modelo están presentes'

        _run_one(results, 'Claves foráneas', check_foreign_keys, verbose)

        def check_innodb():
            if engine.dialect.name != 'mysql':
                return None, 'No aplica fuera de MySQL/MariaDB'
            inspector = inspect(connection)
            actual_names = inspector.get_table_names()
            actual_by_key = {_key(name): _text(name) for name in actual_names}
            requested_names = [actual_by_key[_key(name)] for name in sorted(expected_tables)
                               if _key(name) in actual_by_key]
            if not requested_names:
                return False, 'No se encontraron tablas del modelo para inspeccionar'
            statement = text(
                'SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES '
                'WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN :table_names'
            ).bindparams(bindparam('table_names', expanding=True))
            rows = connection.execute(statement, {'table_names': requested_names}).all()
            engines = _table_engine_map(rows)
            non_innodb = [name for name in expected_tables
                          if _key(name) not in engines or engines[_key(name)] != 'INNODB']
            if non_innodb:
                details = [f'{name}={engines.get(_key(name))}' for name in sorted(non_innodb)]
                return False, 'Tablas con motor distinto, NULL o ausente: ' + ', '.join(details)
            return True, 'Todas las tablas esperadas usan InnoDB'

        _run_one(results, 'Motor InnoDB', check_innodb, verbose)

        def check_migration_head():
            migration_extension = current_app.extensions['migrate']
            migration_directory = Path(current_app.root_path).parent / migration_extension.directory
            alembic_config = migration_extension.migrate.get_config(directory=migration_directory)
            script = ScriptDirectory.from_config(alembic_config)
            expected_heads = {_key(head) for head in script.get_heads()}
            current_heads = {_key(head) for head in MigrationContext.configure(connection).get_current_heads()}
            at_head = bool(expected_heads) and current_heads == expected_heads
            details = (f'actual={sorted(current_heads) or ["sin migración"]}; '
                       f'head={sorted(expected_heads)}')
            return at_head, details

        _run_one(results, 'Migración Alembic', check_migration_head, verbose)
    return results
