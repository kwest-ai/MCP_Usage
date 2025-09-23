"""Initial tables

Revision ID: 001_initial_tables
Revises: 
Create Date: 2024-09-22 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial_tables'
down_revision = None
depends_on = None


def upgrade() -> None:
    # Create tenant table
    op.create_table('tenant',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )

    # Create test_suite table
    op.create_table('test_suite',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenant.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create test table
    op.create_table('test',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('suite_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('type', sa.String(), nullable=False),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['suite_id'], ['test_suite.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create step table
    op.create_table('step',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('test_id', sa.String(), nullable=False),
        sa.Column('ordinal', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(), nullable=False),
        sa.Column('spec_yaml', sa.Text(), nullable=True),
        sa.Column('spec_json', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['test_id'], ['test.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create exec_env table
    op.create_table('exec_env',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('address', sa.String(), nullable=True),
        sa.Column('vnc_port', sa.Integer(), nullable=True),
        sa.Column('mcp_bridge_port', sa.Integer(), nullable=True),
        sa.Column('device', sa.String(), nullable=True),
        sa.Column('browser', sa.String(), nullable=True),
        sa.Column('heartbeat', sa.DateTime(timezone=True), nullable=True),
        sa.Column('state', sa.Enum('NEW', 'SPINNING_UP', 'READY', 'RUNNING_TEST', 'TERMINATED', 'FAILED', name='execenvstate'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # Create session table
    op.create_table('session',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('test_id', sa.String(), nullable=False),
        sa.Column('exec_env_id', sa.String(), nullable=True),
        sa.Column('trigger', sa.String(), nullable=True),
        sa.Column('status', sa.Enum('QUEUED', 'PROVISIONING', 'RUNNING', 'PASSED', 'FAILED', 'CANCELLED', 'TIMEOUT', name='sessionstatus'), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stats', sa.JSON(), nullable=False),
        sa.Column('artifacts', sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(['exec_env_id'], ['exec_env.id'], ),
        sa.ForeignKeyConstraint(['test_id'], ['test.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create step_result table
    op.create_table('step_result',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('session_id', sa.String(), nullable=False),
        sa.Column('step_id', sa.String(), nullable=False),
        sa.Column('ordinal', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('logs_address', sa.Text(), nullable=True),
        sa.Column('screenshot_address', sa.Text(), nullable=True),
        sa.Column('video_address', sa.Text(), nullable=True),
        sa.Column('step_metadata', sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['session.id'], ),
        sa.ForeignKeyConstraint(['step_id'], ['step.id'], ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('step_result')
    op.drop_table('session')
    op.drop_table('exec_env')
    op.drop_table('step')
    op.drop_table('test')
    op.drop_table('test_suite')
    op.drop_table('tenant')