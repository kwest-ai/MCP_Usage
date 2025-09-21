"""Initial schema for QA test execution system

Revision ID: 001_initial_schema
Revises: 
Create Date: 2025-09-17 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create tenants table
    op.create_table('tenants',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # Create projects table
    op.create_table('projects',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create test_specs table
    op.create_table('test_specs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('mode', sa.String(length=50), nullable=False),
        sa.Column('plan_json', sa.JSON(), nullable=False),
        sa.Column('tags', sa.ARRAY(sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("mode IN ('manual', 'scenario', 'compiled')", name='check_test_mode'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ),
        sa.PrimaryKeyConstraint('id')
    )

    # Create runs table
    op.create_table('runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('test_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('browser_matrix', sa.JSON(), nullable=False),
        sa.Column('env_json', sa.JSON(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.CheckConstraint("status IN ('queued', 'running', 'passed', 'failed', 'canceled')", name='check_run_status'),
        sa.ForeignKeyConstraint(['test_id'], ['test_specs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create index on runs status
    op.create_index('idx_runs_status', 'runs', ['status'], unique=False)

    # Create run_artifacts table
    op.create_table('run_artifacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('run_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kind', sa.String(length=50), nullable=False),
        sa.Column('uri', sa.Text(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('size_bytes', sa.BigInteger(), nullable=True),
        sa.Column('step_index', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("kind IN ('screenshot', 'trace', 'har', 'aria', 'pdf', 'log')", name='check_artifact_kind'),
        sa.ForeignKeyConstraint(['run_id'], ['runs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create index on run_artifacts run_id
    op.create_index('idx_artifacts_run', 'run_artifacts', ['run_id'], unique=False)

    # Create run_audit_events table
    op.create_table('run_audit_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('run_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('ts', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['runs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create index on run_audit_events run_id and ts
    op.create_index('idx_run_audit_run_ts', 'run_audit_events', ['run_id', 'ts'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_index('idx_run_audit_run_ts', table_name='run_audit_events')
    op.drop_table('run_audit_events')
    
    op.drop_index('idx_artifacts_run', table_name='run_artifacts')
    op.drop_table('run_artifacts')
    
    op.drop_index('idx_runs_status', table_name='runs')
    op.drop_table('runs')
    
    op.drop_table('test_specs')
    op.drop_table('projects')
    op.drop_table('tenants')