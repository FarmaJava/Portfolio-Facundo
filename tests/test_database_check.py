from types import SimpleNamespace

from sqlalchemy import create_engine, text

from app.extensions import db as real_db
from app.services import database_check


def test_information_schema_engine_rows_accept_tuples_rows_bytes_case_and_nulls():
    engine = create_engine('sqlite://')
    with engine.connect() as connection:
        sqlalchemy_row = connection.execute(text(
            "SELECT 'SKILLS' AS TABLE_NAME, 'InnoDB' AS ENGINE"
        )).one()
    values = database_check._table_engine_map([
        (b'USERS', b'InnoDB'),
        sqlalchemy_row,
        {'table_name': 'PROJECTS', 'engine': 'innodb'},
        ('BROKEN_TABLE', None),
    ])
    assert values == {
        'users': 'INNODB', 'skills': 'INNODB',
        'projects': 'INNODB', 'broken_table': None,
    }


class FakeResult:
    def __init__(self, value=None, rows=()):
        self.value = value
        self.rows = rows

    def scalar_one(self):
        return self.value

    def all(self):
        return self.rows


class FakeConnection:
    def __init__(self, tables, rows, fail_information_schema=False):
        self.tables = tables
        self.rows = rows
        self.fail_information_schema = fail_information_schema

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, statement, _parameters=None):
        sql = str(statement)
        if 'SELECT 1' in sql:
            return FakeResult(value=1)
        if 'SELECT VERSION()' in sql:
            return FakeResult(value='10.11.18-MariaDB-0+deb12u1')
        if 'information_schema.TABLES' in sql:
            if self.fail_information_schema:
                raise TypeError('simulated information_schema row type mismatch')
            return FakeResult(rows=self.rows)
        raise AssertionError(f'Unexpected diagnostic query: {sql}')


class FakeInspector:
    def __init__(self, metadata):
        self.metadata = metadata

    def get_table_names(self):
        return list(self.metadata.tables)

    def get_foreign_keys(self, table_name):
        table = self.metadata.tables[table_name]
        constraints = {}
        for foreign_key in table.foreign_keys:
            key = foreign_key.constraint.name or f'{foreign_key.parent.name}_{foreign_key.column.name}'
            item = constraints.setdefault(key, {
                'constrained_columns': [], 'referred_table': foreign_key.column.table.name,
                'referred_columns': [], 'options': {'ondelete': foreign_key.ondelete},
            })
            item['constrained_columns'].append(foreign_key.parent.name)
            item['referred_columns'].append(foreign_key.column.name)
        return list(constraints.values())


class FakeEngine:
    class Dialect:
        name = 'mysql'

    dialect = Dialect()

    def __init__(self, metadata, rows=(), fail_information_schema=False):
        self.metadata = metadata
        self.rows = rows
        self.fail_information_schema = fail_information_schema

    def connect(self):
        return FakeConnection(self.metadata.tables, self.rows, self.fail_information_schema)


def prepare_fake_mariadb(monkeypatch, metadata, *, rows=(), fail_information_schema=False):
    engine = FakeEngine(metadata, rows, fail_information_schema)
    monkeypatch.setattr(database_check, 'db', SimpleNamespace(engine=engine, metadata=metadata))
    monkeypatch.setattr(database_check, 'inspect', lambda _connection: FakeInspector(metadata))

    class FakeMigrationContext:
        @classmethod
        def configure(cls, _connection):
            return SimpleNamespace(get_current_heads=lambda: ['test-head'])

    class FakeScriptDirectory:
        @classmethod
        def from_config(cls, _config):
            return SimpleNamespace(get_heads=lambda: ['test-head'])

    monkeypatch.setattr(database_check, 'MigrationContext', FakeMigrationContext)
    monkeypatch.setattr(database_check, 'ScriptDirectory', FakeScriptDirectory)


def test_mariadb_information_schema_bytes_and_uppercase_pass(app, monkeypatch):
    metadata = real_db.metadata
    rows = [(name.upper().encode(), b'InnoDB') for name in metadata.tables]
    prepare_fake_mariadb(monkeypatch, metadata, rows=rows)
    with app.app_context():
        results = dict((label, (passed, detail)) for label, passed, detail in database_check.run_database_checks())
    assert results['Motor InnoDB'][0] is True
    assert results['Migración Alembic'][0] is True


def test_mariadb_innodb_error_is_reported_and_migration_check_still_runs(app, monkeypatch):
    metadata = real_db.metadata
    prepare_fake_mariadb(monkeypatch, metadata, fail_information_schema=True)
    with app.app_context():
        results = dict((label, (passed, detail))
                       for label, passed, detail in database_check.run_database_checks())
    assert results['Motor InnoDB'][0] is False
    assert 'simulated information_schema row type mismatch' in results['Motor InnoDB'][1]
    assert results['Migración Alembic'][0] is True


def test_verbose_check_includes_traceback_for_a_failed_subcheck(app, monkeypatch):
    metadata = real_db.metadata
    prepare_fake_mariadb(monkeypatch, metadata, fail_information_schema=True)
    with app.app_context():
        results = dict((label, (passed, detail))
                       for label, passed, detail in database_check.run_database_checks(verbose=True))
    assert results['Motor InnoDB'][0] is False
    assert 'Traceback (most recent call last)' in results['Motor InnoDB'][1]
