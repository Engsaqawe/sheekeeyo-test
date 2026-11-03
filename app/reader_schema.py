from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, ForeignKey, Integer, inspect

from app.extensions import db


def ensure_reader_schema():
    inspector = inspect(db.engine)
    if not inspector.has_table('users'):
        return
    columns = {column['name']: column for column in inspector.get_columns('users')}
    required = [name for name in ('username', 'password_hash') if not columns[name]['nullable']]
    add_submitter = inspector.has_table('stories') and 'submitter_id' not in {
        column['name'] for column in inspector.get_columns('stories')}
    if not required and not add_submitter:
        return

    # Alembic preserves existing rows and constraints when SQLite needs a table rebuild.
    with db.engine.begin() as connection:
        operations = Operations(MigrationContext.configure(connection))
        if required:
            with operations.batch_alter_table('users') as batch:
                for name in required:
                    batch.alter_column(name, existing_type=columns[name]['type'], nullable=True)
        if add_submitter:
            with operations.batch_alter_table('stories') as batch:
                batch.add_column(Column('submitter_id', Integer,
                                        ForeignKey('users.id', name='fk_stories_submitter_users'),
                                        nullable=True))
