"""Persistent agent registry: frozen schema and lossless foundation import."""
from uuid import NAMESPACE_URL, uuid5
import json
from alembic import op
from sqlalchemy import text

revision = "0002_registry"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None

SCHEMA = (
    'CREATE TABLE investigations (\n\tobjective TEXT NOT NULL, \n\tstatus VARCHAR(24) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id)\n)',
    'CREATE INDEX ix_investigations_created_at ON investigations (created_at)',
    'CREATE INDEX ix_investigations_status ON investigations (status)',
    'CREATE TABLE organizations (\n\tslug VARCHAR(80) NOT NULL, \n\tname VARCHAR(160) COLLATE "NOCASE" NOT NULL, \n\tdescription TEXT NOT NULL, \n\tsynthetic BOOLEAN NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT ck_organization_synthetic CHECK (synthetic = 1), \n\tUNIQUE (slug), \n\tUNIQUE (name)\n)',
    'CREATE INDEX ix_organizations_created_at ON organizations (created_at)',
    'CREATE TABLE simulation_runs (\n\tscenario VARCHAR(120) NOT NULL, \n\tstatus VARCHAR(24) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id)\n)',
    'CREATE INDEX ix_simulation_runs_created_at ON simulation_runs (created_at)',
    'CREATE TABLE agents (\n\tpublic_id VARCHAR(100) NOT NULL, \n\tdisplay_name VARCHAR(120) COLLATE "NOCASE" NOT NULL, \n\tdescription TEXT NOT NULL, \n\torganization_id VARCHAR(36) NOT NULL, \n\tagent_version VARCHAR(40) NOT NULL, \n\tknowledge_domains JSON NOT NULL, \n\toperational_scope JSON NOT NULL, \n\tstatus VARCHAR(24) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_agent_owner_name UNIQUE (organization_id, display_name), \n\tUNIQUE (public_id), \n\tFOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE RESTRICT\n)',
    'CREATE INDEX ix_agents_created_at ON agents (created_at)',
    'CREATE INDEX ix_agents_display_name ON agents (display_name)',
    'CREATE INDEX ix_agents_organization_id ON agents (organization_id)',
    'CREATE INDEX ix_agents_status ON agents (status)',
    "CREATE TABLE agent_availability (\n\tagent_id VARCHAR(36) NOT NULL, \n\tstatus VARCHAR(16) NOT NULL, \n\tmax_concurrent_tasks INTEGER NOT NULL, \n\tnote VARCHAR(240) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT ck_availability_status CHECK (status IN ('available','busy','offline','paused')), \n\tCONSTRAINT ck_availability_capacity CHECK (max_concurrent_tasks BETWEEN 1 AND 16), \n\tUNIQUE (agent_id), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE CASCADE\n)",
    'CREATE INDEX ix_agent_availability_created_at ON agent_availability (created_at)',
    'CREATE INDEX ix_agent_availability_status ON agent_availability (status)',
    'CREATE TABLE agent_capabilities (\n\tagent_id VARCHAR(36) NOT NULL, \n\tslug VARCHAR(80) NOT NULL, \n\tname VARCHAR(120) NOT NULL, \n\tdescription TEXT NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_agent_capability UNIQUE (agent_id, slug), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE CASCADE\n)',
    'CREATE INDEX ix_agent_capabilities_agent_id ON agent_capabilities (agent_id)',
    'CREATE INDEX ix_agent_capabilities_created_at ON agent_capabilities (created_at)',
    'CREATE INDEX ix_agent_capabilities_slug ON agent_capabilities (slug)',
    "CREATE TABLE agent_identities (\n\tagent_id VARCHAR(36) NOT NULL, \n\tpublic_key VARCHAR(64) NOT NULL, \n\talgorithm VARCHAR(16) NOT NULL, \n\tepoch INTEGER NOT NULL, \n\texpires_at DATETIME NOT NULL, \n\trevoked_at DATETIME, \n\tauthority VARCHAR(80) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_identity_epoch UNIQUE (agent_id, epoch), \n\tCONSTRAINT ck_identity_algorithm CHECK (algorithm = 'Ed25519'), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tUNIQUE (public_key)\n)",
    'CREATE INDEX ix_agent_identities_agent_id ON agent_identities (agent_id)',
    'CREATE INDEX ix_agent_identities_created_at ON agent_identities (created_at)',
    'CREATE UNIQUE INDEX uq_active_agent_identity ON agent_identities (agent_id) WHERE revoked_at IS NULL',
    "CREATE TABLE agent_permissions (\n\tagent_id VARCHAR(36) NOT NULL, \n\taction VARCHAR(80) NOT NULL, \n\tscope VARCHAR(120) NOT NULL, \n\teffect VARCHAR(8) NOT NULL, \n\treason TEXT NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_permission_rule UNIQUE (agent_id, action, scope, effect), \n\tCONSTRAINT ck_permission_effect CHECK (effect IN ('allow','deny')), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE CASCADE\n)",
    'CREATE INDEX ix_agent_permissions_action ON agent_permissions (action)',
    'CREATE INDEX ix_agent_permissions_agent_id ON agent_permissions (agent_id)',
    'CREATE INDEX ix_agent_permissions_created_at ON agent_permissions (created_at)',
    "CREATE TABLE agent_tasks (\n\trequester_id VARCHAR(36) NOT NULL, \n\tassignee_id VARCHAR(36) NOT NULL, \n\tinvestigation_id VARCHAR(36), \n\tobjective TEXT NOT NULL, \n\tscope VARCHAR(120) NOT NULL, \n\tstatus VARCHAR(20) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT ck_task_distinct_agents CHECK (requester_id != assignee_id), \n\tCONSTRAINT ck_task_status CHECK (status IN ('pending','active','declined','cancelled','completed')), \n\tFOREIGN KEY(requester_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(assignee_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(investigation_id) REFERENCES investigations (id)\n)",
    'CREATE INDEX ix_agent_tasks_assignee_id ON agent_tasks (assignee_id)',
    'CREATE INDEX ix_agent_tasks_created_at ON agent_tasks (created_at)',
    'CREATE INDEX ix_agent_tasks_investigation_id ON agent_tasks (investigation_id)',
    'CREATE INDEX ix_agent_tasks_requester_id ON agent_tasks (requester_id)',
    'CREATE INDEX ix_agent_tasks_scope ON agent_tasks (scope)',
    'CREATE INDEX ix_agent_tasks_status ON agent_tasks (status)',
    'CREATE TABLE audit_events (\n\tagent_id VARCHAR(36), \n\tevent_type VARCHAR(80) NOT NULL, \n\tcriterion TEXT NOT NULL, \n\tdetails JSON NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id)\n)',
    'CREATE INDEX ix_audit_events_agent_id ON audit_events (agent_id)',
    'CREATE INDEX ix_audit_events_created_at ON audit_events (created_at)',
    'CREATE INDEX ix_audit_events_event_type ON audit_events (event_type)',
    'CREATE TABLE evidence_records (\n\tinvestigation_id VARCHAR(36) NOT NULL, \n\tagent_id VARCHAR(36), \n\tparent_id VARCHAR(36), \n\tkind VARCHAR(24) NOT NULL, \n\tsummary TEXT NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(investigation_id) REFERENCES investigations (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(agent_id) REFERENCES agents (id), \n\tFOREIGN KEY(parent_id) REFERENCES evidence_records (id)\n)',
    'CREATE INDEX ix_evidence_records_created_at ON evidence_records (created_at)',
    'CREATE INDEX ix_evidence_records_investigation_id ON evidence_records (investigation_id)',
    'CREATE INDEX ix_evidence_records_kind ON evidence_records (kind)',
    'CREATE TABLE agent_messages (\n\ttask_id VARCHAR(36) NOT NULL, \n\tsender_id VARCHAR(36) NOT NULL, \n\trecipient_id VARCHAR(36) NOT NULL, \n\tidentity_id VARCHAR(36) NOT NULL, \n\taction VARCHAR(80) NOT NULL, \n\tscope VARCHAR(120) NOT NULL, \n\tenvelope JSON NOT NULL, \n\tsignature VARCHAR(96) NOT NULL, \n\tdigest VARCHAR(64) NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT ck_message_distinct_agents CHECK (sender_id != recipient_id), \n\tFOREIGN KEY(task_id) REFERENCES agent_tasks (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(sender_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(recipient_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(identity_id) REFERENCES agent_identities (id) ON DELETE RESTRICT\n)',
    'CREATE INDEX ix_agent_messages_created_at ON agent_messages (created_at)',
    'CREATE INDEX ix_agent_messages_recipient_id ON agent_messages (recipient_id)',
    'CREATE INDEX ix_agent_messages_sender_id ON agent_messages (sender_id)',
    'CREATE INDEX ix_agent_messages_task_id ON agent_messages (task_id)',
    'CREATE INDEX ix_inbox_order ON agent_messages (recipient_id, created_at)',
    "CREATE TABLE contributions (\n\tagent_id VARCHAR(36) NOT NULL, \n\ttask_id VARCHAR(36) NOT NULL, \n\tcapability_id VARCHAR(36) NOT NULL, \n\tsummary TEXT NOT NULL, \n\tverification_status VARCHAR(16) NOT NULL, \n\tverified_at DATETIME, \n\tverification_criterion TEXT, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT ck_contribution_status CHECK (verification_status IN ('unverified','verified','rejected')), \n\tCONSTRAINT ck_verified_contribution_basis CHECK (verification_status != 'verified' OR (verified_at IS NOT NULL AND verification_criterion IS NOT NULL)), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(task_id) REFERENCES agent_tasks (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(capability_id) REFERENCES agent_capabilities (id) ON DELETE RESTRICT\n)",
    'CREATE INDEX ix_contributions_agent_id ON contributions (agent_id)',
    'CREATE INDEX ix_contributions_capability_id ON contributions (capability_id)',
    'CREATE INDEX ix_contributions_created_at ON contributions (created_at)',
    'CREATE INDEX ix_contributions_task_id ON contributions (task_id)',
    'CREATE INDEX ix_contributions_verification_status ON contributions (verification_status)',
    'CREATE TABLE agent_relationships (\n\tsource_agent_id VARCHAR(36) NOT NULL, \n\ttarget_agent_id VARCHAR(36) NOT NULL, \n\ttask_id VARCHAR(36) NOT NULL, \n\tcontribution_id VARCHAR(36) NOT NULL, \n\tverified_at DATETIME NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tCONSTRAINT uq_collaboration_edge UNIQUE (source_agent_id, target_agent_id, task_id), \n\tCONSTRAINT ck_relationship_distinct_agents CHECK (source_agent_id != target_agent_id), \n\tFOREIGN KEY(source_agent_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(target_agent_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(task_id) REFERENCES agent_tasks (id) ON DELETE RESTRICT, \n\tFOREIGN KEY(contribution_id) REFERENCES contributions (id) ON DELETE RESTRICT\n)',
    'CREATE INDEX ix_agent_relationships_created_at ON agent_relationships (created_at)',
    'CREATE INDEX ix_agent_relationships_source_agent_id ON agent_relationships (source_agent_id)',
    'CREATE INDEX ix_agent_relationships_target_agent_id ON agent_relationships (target_agent_id)',
    'CREATE TABLE reputation_events (\n\tagent_id VARCHAR(36) NOT NULL, \n\tcontribution_id VARCHAR(36), \n\tcriterion TEXT NOT NULL, \n\tdelta FLOAT NOT NULL, \n\tid VARCHAR(36) NOT NULL, \n\tcreated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tupdated_at DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(agent_id) REFERENCES agents (id) ON DELETE RESTRICT, \n\tUNIQUE (contribution_id), \n\tFOREIGN KEY(contribution_id) REFERENCES contributions (id) ON DELETE RESTRICT\n)',
    'CREATE INDEX ix_reputation_events_agent_id ON reputation_events (agent_id)',
    'CREATE INDEX ix_reputation_events_created_at ON reputation_events (created_at)',
)

LEGACY = ("agents", "investigations", "evidence_records", "reputation_events", "simulation_runs")

def upgrade():
    connection = op.get_bind()
    rows = {name: [dict(row) for row in connection.execute(text(f"SELECT * FROM {name}")).mappings()] for name in LEGACY}
    for name in LEGACY:
        op.rename_table(name, "legacy_" + name)
    for statement in SCHEMA:
        connection.execute(text(statement))

    def insert(table, values):
        names = list(values)
        connection.execute(text(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join(':' + key for key in names)})"), values)

    owners = {}
    for row in rows["agents"]:
        owner = row.pop("owner")
        if owner not in owners:
            organization_id = str(uuid5(NAMESPACE_URL, "trace-legacy-owner:" + owner))
            owners[owner] = organization_id
            insert("organizations", {"id": organization_id, "name": owner, "slug": "legacy-" + organization_id, "description": "Imported fictional foundation owner; capabilities remain undeclared.", "synthetic": 1})
        insert("agents", {"id": row["id"], "created_at": row["created_at"], "updated_at": row["created_at"], "public_id": "trace:agent:" + row["id"], "display_name": row["name"], "description": row["description"], "organization_id": owners[owner], "agent_version": "0.0.0", "knowledge_domains": "[]", "operational_scope": json.dumps(["legacy:" + owners[owner]]), "status": row["status"]})
        insert("agent_availability", {"id": str(uuid5(NAMESPACE_URL, "trace-legacy-availability:" + row["id"])), "agent_id": row["id"], "status": "offline", "max_concurrent_tasks": 1, "note": "Imported legacy record; owner must declare operational availability."})
    for name in LEGACY[1:]:
        for row in rows[name]:
            row["updated_at"] = row["created_at"]
            if name == "reputation_events":
                row["delta"] = 0
            insert(name, row)
    for name in ("reputation_events", "evidence_records", "simulation_runs", "investigations", "agents"):
        op.drop_table("legacy_" + name)

def downgrade():
    raise RuntimeError("Registry downgrade would discard ownership and signed-message history; restore a reviewed database backup instead.")
