"""add enable_vnc and created_by to runs table

Revision ID: 9570d2b6cbf1
Revises: 004_mcp_tables_exist
Create Date: 2025-09-20 00:19:18.194401

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9570d2b6cbf1'
down_revision = '004_mcp_tables_exist'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add enable_vnc column to runs table
    op.add_column('runs', sa.Column('enable_vnc', sa.Boolean(), nullable=False, server_default='false'))
    
    # Add created_by column to runs table  
    op.add_column('runs', sa.Column('created_by', sa.String(length=255), nullable=False, server_default='system'))
    
    # Add job_id column to runs table (if not exists)
    op.add_column('runs', sa.Column('job_id', sa.String(length=255), nullable=True))


def downgrade() -> None:
    # Remove the added columns
    op.drop_column('runs', 'job_id')
    op.drop_column('runs', 'created_by')
    op.drop_column('runs', 'enable_vnc')