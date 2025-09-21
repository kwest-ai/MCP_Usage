"""add sessions and mcp support

Revision ID: 004_mcp_tables_exist
Revises: 003_audit_telemetry
Create Date: 2025-09-19 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision = '004_mcp_tables_exist'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Tables already exist in development - verify and skip if present."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = inspector.get_table_names()
    
    # Tables already exist, verify they have the right columns
    if 'test_sessions' in existing_tables and 'session_tasks' in existing_tables:
        # Check if is_mcp column exists in test_sessions
        test_sessions_columns = [col['name'] for col in inspector.get_columns('test_sessions')]
        if 'is_mcp' not in test_sessions_columns:
            op.add_column('test_sessions', sa.Column('is_mcp', sa.Boolean(), nullable=False, server_default='false'))
        
        # Check if MCP columns exist in session_tasks
        session_tasks_columns = [col['name'] for col in inspector.get_columns('session_tasks')]
        if 'mcp_tool' not in session_tasks_columns:
            op.add_column('session_tasks', sa.Column('mcp_tool', sa.String(), nullable=True))
        if 'mcp_args' not in session_tasks_columns:
            op.add_column('session_tasks', sa.Column('mcp_args', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
        if 'result' not in session_tasks_columns:
            op.add_column('session_tasks', sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
            
        # Add constraint if it doesn't exist
        try:
            op.create_check_constraint(
                'check_task_or_mcp',
                'session_tasks', 
                '(task_type IS NOT NULL AND mcp_tool IS NULL) OR (task_type IS NULL AND mcp_tool IS NOT NULL)'
            )
        except:
            # Constraint might already exist
            pass
    else:
        # Tables don't exist, create them
        if 'test_sessions' not in existing_tables:
            op.create_table('test_sessions',
                sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=uuid.uuid4),
                sa.Column('title', sa.String(), nullable=False),
                sa.Column('description', sa.Text(), nullable=True),
                sa.Column('status', sa.String(), nullable=False, server_default='pending'),
                sa.Column('is_mcp', sa.Boolean(), nullable=False, server_default='false'),
                sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
                sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
                sa.Column('started_at', sa.DateTime(), nullable=True),
                sa.Column('completed_at', sa.DateTime(), nullable=True),
                sa.PrimaryKeyConstraint('id')
            )
            op.create_index('ix_test_sessions_id', 'test_sessions', ['id'], unique=False)

        if 'session_tasks' not in existing_tables:
            op.create_table('session_tasks',
                sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, default=uuid.uuid4),
                sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
                sa.Column('task_type', sa.String(), nullable=True),
                sa.Column('task_config', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
                sa.Column('status', sa.String(), nullable=False, server_default='pending'),
                sa.Column('order', sa.Integer(), nullable=False),
                sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
                sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
                sa.Column('started_at', sa.DateTime(), nullable=True),
                sa.Column('completed_at', sa.DateTime(), nullable=True),
                sa.Column('error_message', sa.Text(), nullable=True),
                # MCP support columns
                sa.Column('mcp_tool', sa.String(), nullable=True),
                sa.Column('mcp_args', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
                sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
                sa.ForeignKeyConstraint(['session_id'], ['test_sessions.id'], ondelete='CASCADE'),
                sa.PrimaryKeyConstraint('id'),
                # Ensure either task_type OR mcp_tool is provided, but not both
                sa.CheckConstraint(
                    '(task_type IS NOT NULL AND mcp_tool IS NULL) OR (task_type IS NULL AND mcp_tool IS NOT NULL)',
                    name='check_task_or_mcp'
                )
            )
            op.create_index('ix_session_tasks_id', 'session_tasks', ['id'], unique=False)
            op.create_index('ix_session_tasks_session_id', 'session_tasks', ['session_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_session_tasks_session_id', table_name='session_tasks')
    op.drop_index('ix_session_tasks_id', table_name='session_tasks')
    op.drop_table('session_tasks')
    op.drop_index('ix_test_sessions_id', table_name='test_sessions')
    op.drop_table('test_sessions')