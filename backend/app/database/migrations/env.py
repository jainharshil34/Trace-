from alembic import context
from app.database.models import Base


def run(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True, compare_type=True, transactional_ddl=True)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if context.is_offline_mode():
    raise RuntimeError("TRACE's legacy data import requires an online SQLite connection")
if connection is not None:
    run(connection)
else:
    from app.core.config import Settings
    from app.database.session import build_engine
    engine = build_engine(Settings())
    try:
        with engine.connect() as connection:
            run(connection)
    finally:
        engine.dispose()
