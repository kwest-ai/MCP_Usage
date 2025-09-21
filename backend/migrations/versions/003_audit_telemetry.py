"""
Add audit events and performance metrics tables

Revision ID: 003_audit_telemetry
Revises: 001_initial_schema
Create Date: 2024-12-14 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '003_audit_telemetry'
down_revision = '001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add audit events and performance metrics tables"""
    
    # Create audit_events table
    op.create_table(
        'audit_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', sa.String(255), nullable=False, index=True),
        sa.Column('user_id', sa.String(255), nullable=True, index=True),
        sa.Column('session_id', sa.String(255), nullable=True, index=True),
        
        # Event identification
        sa.Column('event_type', sa.String(100), nullable=False, index=True),
        sa.Column('event_category', sa.String(50), nullable=False, index=True),
        sa.Column('event_action', sa.String(100), nullable=False),
        
        # Context
        sa.Column('resource_type', sa.String(100), nullable=True),
        sa.Column('resource_id', sa.String(255), nullable=True, index=True),
        sa.Column('resource_name', sa.String(255), nullable=True),
        
        # Request details
        sa.Column('method', sa.String(10), nullable=True),
        sa.Column('path', sa.String(500), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        
        # Timing
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        sa.Column('duration_ms', sa.Float, nullable=True),
        
        # Data
        sa.Column('request_data', postgresql.JSONB, nullable=True),
        sa.Column('response_data', postgresql.JSONB, nullable=True),
        sa.Column('meta_data', postgresql.JSONB, nullable=True),
        
        # Status
        sa.Column('success', sa.Boolean, nullable=False, default=True),
        sa.Column('error_code', sa.String(50), nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        
        # Compliance
        sa.Column('sensitive_data', sa.Boolean, nullable=False, default=False),
        sa.Column('retention_days', sa.Integer, nullable=False, default=365),
    )
    
    # Create performance_metrics table
    op.create_table(
        'performance_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', sa.String(255), nullable=False, index=True),
        
        # Metric identification
        sa.Column('metric_name', sa.String(100), nullable=False, index=True),
        sa.Column('metric_type', sa.String(50), nullable=False),
        sa.Column('metric_category', sa.String(50), nullable=False, index=True),
        
        # Values
        sa.Column('value', sa.Float, nullable=False),
        sa.Column('count', sa.Integer, nullable=True),
        sa.Column('min_value', sa.Float, nullable=True),
        sa.Column('max_value', sa.Float, nullable=True),
        sa.Column('avg_value', sa.Float, nullable=True),
        
        # Context
        sa.Column('labels', postgresql.JSONB, nullable=True),
        sa.Column('tags', postgresql.JSONB, nullable=True),
        
        # Timing
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        sa.Column('window_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('window_end', sa.DateTime(timezone=True), nullable=True),
    )
    
    # Create indexes for better query performance
    
    # Audit events indexes
    op.create_index('idx_audit_events_tenant_timestamp', 'audit_events', ['tenant_id', 'timestamp'])
    op.create_index('idx_audit_events_user_timestamp', 'audit_events', ['user_id', 'timestamp'])
    op.create_index('idx_audit_events_resource', 'audit_events', ['resource_type', 'resource_id'])
    op.create_index('idx_audit_events_event_type_category', 'audit_events', ['event_type', 'event_category'])
    op.create_index('idx_audit_events_success_timestamp', 'audit_events', ['success', 'timestamp'])
    
    # Performance metrics indexes
    op.create_index('idx_metrics_tenant_timestamp', 'performance_metrics', ['tenant_id', 'timestamp'])
    op.create_index('idx_metrics_name_category', 'performance_metrics', ['metric_name', 'metric_category'])
    op.create_index('idx_metrics_type_timestamp', 'performance_metrics', ['metric_type', 'timestamp'])
    
    # Create partial indexes for recent data (last 30 days)
    # Note: Commented out due to PostgreSQL IMMUTABLE function requirement
    # op.execute("""
    #     CREATE INDEX idx_audit_events_recent 
    #     ON audit_events (timestamp DESC) 
    #     WHERE timestamp > NOW() - INTERVAL '30 days'
    # """)
    
    # op.execute("""
    #     CREATE INDEX idx_metrics_recent 
    #     ON performance_metrics (timestamp DESC) 
    #     WHERE timestamp > NOW() - INTERVAL '30 days'
    # """)


def downgrade() -> None:
    """Remove audit events and performance metrics tables"""
    
    # Drop indexes first
    op.drop_index('idx_metrics_recent', table_name='performance_metrics')
    op.drop_index('idx_audit_events_recent', table_name='audit_events')
    
    op.drop_index('idx_metrics_type_timestamp', table_name='performance_metrics')
    op.drop_index('idx_metrics_name_category', table_name='performance_metrics')
    op.drop_index('idx_metrics_tenant_timestamp', table_name='performance_metrics')
    
    op.drop_index('idx_audit_events_success_timestamp', table_name='audit_events')
    op.drop_index('idx_audit_events_event_type_category', table_name='audit_events')
    op.drop_index('idx_audit_events_resource', table_name='audit_events')
    op.drop_index('idx_audit_events_user_timestamp', table_name='audit_events')
    op.drop_index('idx_audit_events_tenant_timestamp', table_name='audit_events')
    
    # Drop tables
    op.drop_table('performance_metrics')
    op.drop_table('audit_events')