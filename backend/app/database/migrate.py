"""Apply Alembic revisions to fresh or recognized legacy TRACE databases."""
from pathlib import Path
import argparse

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text


def migration_config(connection) -> Config:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    config.attributes["connection"] = connection
    return config


def upgrade_database(engine: Engine) -> None:
    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())
        config = migration_config(connection)
        if tables and "alembic_version" not in tables:
            legacy = {"agents", "investigations", "evidence_records", "reputation_events", "simulation_runs"}
            agent_columns = {column["name"] for column in inspect(connection).get_columns("agents")} if "agents" in tables else set()
            if tables != legacy or agent_columns != {"id", "created_at", "name", "owner", "description", "status"}:
                raise RuntimeError("Unrecognized database schema; refusing to stamp or overwrite it")
            command.stamp(config, "0001_foundation")
        command.upgrade(config, "head")
        violations = connection.execute(text("PRAGMA foreign_key_check")).all()
        if violations:
            raise RuntimeError("Migration detected invalid foreign-key references")


def main():
    from app.core.config import Settings
    from app.database.session import build_engine
    parser = argparse.ArgumentParser(description="TRACE Alembic migration tool")
    parser.add_argument("action", choices=["upgrade", "current"], default="upgrade", nargs="?")
    args = parser.parse_args()
    engine = build_engine(Settings())
    try:
        if args.action == "upgrade":
            upgrade_database(engine)
        with engine.connect() as connection:
            command.current(migration_config(connection), verbose=True)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
