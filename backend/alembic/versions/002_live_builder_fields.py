"""Add fields for live builder and richer execution metadata

Revision ID: 002_live_builder_fields
Revises: 001_initial_tables
Create Date: 2025-09-22 20:52:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '002_live_builder_fields'
down_revision = '001_initial_tables'
depends_on = None


def upgrade() -> None:
    # session: execution_mode, created_at
    with op.batch_alter_table('session') as batch_op:
        batch_op.add_column(sa.Column('execution_mode', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(timezone=True), nullable=True))

    # step: additional live fields
    with op.batch_alter_table('step') as batch_op:
        batch_op.add_column(sa.Column('name', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('description', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('last_execution_status', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('last_execution_result', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('is_active', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True))

    # step_result: rich execution details
    with op.batch_alter_table('step_result') as batch_op:
        batch_op.add_column(sa.Column('execution_details', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('error_message', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('execution_time_ms', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('created_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('step_result') as batch_op:
        batch_op.drop_column('created_at')
        batch_op.drop_column('execution_time_ms')
        batch_op.drop_column('error_message')
        batch_op.drop_column('execution_details')

    with op.batch_alter_table('step') as batch_op:
        batch_op.drop_column('updated_at')
        batch_op.drop_column('created_at')
        batch_op.drop_column('is_active')
        batch_op.drop_column('last_execution_result')
        batch_op.drop_column('last_execution_status')
        batch_op.drop_column('description')
        batch_op.drop_column('name')

    with op.batch_alter_table('session') as batch_op:
        batch_op.drop_column('created_at')
        batch_op.drop_column('execution_mode')
