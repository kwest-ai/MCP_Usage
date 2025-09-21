"""update_test_sessions_schema

Revision ID: a66b00f7ce4e
Revises: 004_mcp_tables_exist
Create Date: 2025-09-20 02:16:49.760026

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'a66b00f7ce4e'
down_revision = '004_mcp_tables_exist'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # First, drop the session_tasks table that references test_sessions
    op.drop_table('session_tasks')
    
    # Drop the existing test_sessions table (incompatible schema)
    op.drop_table('test_sessions')
    
    # Recreate test_sessions table with correct schema
    op.create_table('test_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='stopped'),
        sa.Column('vnc_host', sa.String(255), nullable=True),
        sa.Column('vnc_port', sa.Integer(), nullable=True),
        sa.Column('created_by', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.CheckConstraint("status IN ('stopped', 'starting', 'active', 'stopping', 'error')", name='check_session_status')
    )
    
    # Create indexes
    op.create_index('ix_test_sessions_id', 'test_sessions', ['id'])
    op.create_index('idx_sessions_status', 'test_sessions', ['status'])
    op.create_index('idx_sessions_project', 'test_sessions', ['project_id'])
    
    # Recreate session_tasks table
    op.create_table('session_tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('task_name', sa.String(255), nullable=False),
        sa.Column('task_type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('command', sa.Text(), nullable=True),
        sa.Column('result', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['test_sessions.id'], ondelete='CASCADE'),
        sa.CheckConstraint("status IN ('pending', 'running', 'completed', 'failed', 'cancelled')", name='check_task_status')
    )
    
    # Create indexes for session_tasks
    op.create_index('ix_session_tasks_id', 'session_tasks', ['id'])
    op.create_index('idx_tasks_session', 'session_tasks', ['session_id'])
    op.create_index('idx_tasks_status', 'session_tasks', ['status'])


def downgrade() -> None:
    # This is a destructive migration, downgrade recreates the old schema
    op.drop_table('session_tasks')
    op.drop_table('test_sessions')
    
    # Recreate the old test_sessions table
    op.create_table('test_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default="'pending'::character varying"),
        sa.Column('is_mcp', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    op.create_index('ix_test_sessions_id', 'test_sessions', ['id'])
    
    # Recreate old session_tasks (if it existed)
    op.create_table('session_tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['session_id'], ['test_sessions.id'], ondelete='CASCADE')
    )