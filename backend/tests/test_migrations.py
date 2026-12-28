from uuid import uuid4

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.migrate import migration_config, upgrade_database
from app.database.models import Agent, Base, EvidenceRecord, ReputationEvent
from app.database.session import build_engine


def test_recognized_unversioned_foundation_is_preserved(tmp_path):
    engine = build_engine(Settings(database_path=tmp_path / "legacy.db", seed_synthetic_agents=False, _env_file=None))
    agent_id, case_id, evidence_id, event_id = (str(uuid4()) for _ in range(4))
    with engine.begin() as connection:
        command.upgrade(migration_config(connection), "0001_foundation")
        for sql, params in [
            ("INSERT INTO agents VALUES (:id, '2026-12-27 10:00:00', 'LEGACY', 'Fictional legacy owner', 'Original description', 'unverified')", {"id": agent_id}),
            ("INSERT INTO investigations VALUES (:id, '2026-12-27 10:00:00', 'Original fictional objective', 'draft')", {"id": case_id}),
            ("INSERT INTO evidence_records VALUES (:id, '2026-12-27 10:00:00', :case, 'observation', 'Original observation')", {"id": evidence_id, "case": case_id}),
            ("INSERT INTO reputation_events VALUES (:id, '2026-12-27 10:00:00', :agent, 'Legacy criterion, not verified')", {"id": event_id, "agent": agent_id}),
        ]:
            connection.execute(text(sql), params)
        connection.execute(text("DROP TABLE alembic_version"))
    upgrade_database(engine)
    upgrade_database(engine)
    with Session(engine) as session:
        agent = session.get(Agent, agent_id)
        assert agent.display_name == "LEGACY"
        assert agent.organization.name == "Fictional legacy owner"
        assert agent.description == "Original description"
        assert agent.created_at.utcoffset().total_seconds() == 0
        assert session.get(EvidenceRecord, evidence_id).investigation_id == case_id
        assert session.get(ReputationEvent, event_id).delta == 0
        assert session.execute(text("PRAGMA foreign_key_check")).all() == []
        assert session.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0003_professional_memory"
    engine.dispose()


def test_unknown_database_is_not_stamped_or_overwritten(tmp_path):
    engine = build_engine(Settings(database_path=tmp_path / "unrelated.db", _env_file=None))
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE unrelated_project (value TEXT)"))
        connection.execute(text("INSERT INTO unrelated_project VALUES ('preserve')"))
    with pytest.raises(RuntimeError, match="Unrecognized database schema"):
        upgrade_database(engine)
    assert inspect(engine).get_table_names() == ["unrelated_project"]
    with engine.connect() as connection:
        assert connection.execute(text("SELECT value FROM unrelated_project")).scalar() == "preserve"
    engine.dispose()
