"""Professional assessment ledger, capability posteriors and evidence-linked memory."""
import sqlalchemy as sa
from alembic import op

revision='0003_professional_memory'
down_revision='0002_registry'
branch_labels=None
depends_on=None


def record():
    return [sa.Column('id',sa.String(36),primary_key=True),sa.Column('created_at',sa.DateTime(),server_default=sa.text('CURRENT_TIMESTAMP'),nullable=False),sa.Column('updated_at',sa.DateTime(),server_default=sa.text('CURRENT_TIMESTAMP'),nullable=False)]


def ref(name,table,nullable=False,unique=False):
    return sa.Column(name,sa.String(36),sa.ForeignKey(f'{table}.id'),nullable=nullable,unique=unique)


def upgrade():
    op.create_table('professional_work',*record(),sa.Column('work_key',sa.String(200),nullable=False,unique=True),ref('agent_id','agents'),ref('capability_id','agent_capabilities'),ref('requester_id','agents',True),ref('investigation_id','investigations',True),ref('task_id','agent_tasks',True),ref('contribution_id','contributions',True,True),sa.Column('status',sa.String(20),nullable=False),sa.Column('proof',sa.String(20),nullable=False),sa.Column('criterion',sa.Text(),nullable=False),sa.Column('evidence_ids',sa.JSON(),nullable=False),sa.Column('tools',sa.JSON(),nullable=False),sa.Column('source_quality',sa.JSON(),nullable=False),sa.Column('usefulness',sa.JSON(),nullable=False),sa.Column('accepted',sa.Boolean(),nullable=False),sa.Column('finalized_at',sa.DateTime(),nullable=True),sa.CheckConstraint("status IN ('pending','success','failure','neutral','unsupported')",name='ck_professional_status'))
    op.create_table('capability_trust',*record(),ref('agent_id','agents'),ref('capability_id','agent_capabilities',unique=True),sa.Column('successes',sa.Integer(),nullable=False),sa.Column('failures',sa.Integer(),nullable=False),sa.CheckConstraint('successes >= 0 AND failures >= 0',name='ck_trust_nonnegative'))
    op.create_table('professional_events',*record(),sa.Column('request_key',sa.String(200),nullable=False,unique=True),sa.Column('payload_hash',sa.String(64),nullable=False),ref('work_id','professional_work'),sa.Column('status',sa.String(20),nullable=False),sa.Column('criterion',sa.Text(),nullable=False),sa.Column('credited',sa.Boolean(),nullable=False),sa.Column('credit_key',sa.String(64),nullable=True,unique=True),sa.Column('before',sa.JSON(),nullable=False),sa.Column('after',sa.JSON(),nullable=False),sa.Column('evidence_ids',sa.JSON(),nullable=False))
    op.create_index('uq_professional_credit_work','professional_events',['work_id'],unique=True,sqlite_where=sa.text('credited = 1'))
    op.create_table('professional_relationships',*record(),ref('requester_id','agents'),ref('contributor_id','agents'),sa.Column('capability_slug',sa.String(80),nullable=False),sa.Column('successes',sa.Integer(),nullable=False),sa.Column('failures',sa.Integer(),nullable=False),sa.Column('last_interaction',sa.DateTime(),nullable=False),sa.Column('evidence_ids',sa.JSON(),nullable=False),sa.UniqueConstraint('requester_id','contributor_id','capability_slug',name='uq_professional_pair_capability'),sa.CheckConstraint('requester_id != contributor_id',name='ck_professional_pair_distinct'))
    op.create_table('professional_memory',*record(),ref('agent_id','agents'),sa.Column('category',sa.String(40),nullable=False),sa.Column('memory_key',sa.String(200),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('content',sa.JSON(),nullable=False),sa.UniqueConstraint('agent_id','category','memory_key',name='uq_professional_memory'))
    for table in ('professional_work','capability_trust','professional_events','professional_relationships','professional_memory'):
        op.create_index(f'ix_{table}_created_at',table,['created_at'])


def downgrade():
    raise RuntimeError('Professional evidence is retained; restore a reviewed backup instead of destructive downgrade.')
