"""Create optimization_reports and leads tables

Revision ID: 1d083ba153a4
Revises: None
Create Date: 2026-12-19 11:32:49.622623

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '1d083ba153a4'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'optimization_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('workload_input', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('optimization_results', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('current_monthly_cost', sa.Float(), nullable=False),
        sa.Column('optimized_monthly_cost', sa.Float(), nullable=False),
        sa.Column('monthly_savings', sa.Float(), nullable=False),
        sa.Column('annual_savings', sa.Float(), nullable=False),
        sa.Column('savings_percentage', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_optimization_reports_created_at', 'optimization_reports', ['created_at'])
    op.create_index('ix_optimization_reports_monthly_savings', 'optimization_reports', ['monthly_savings'])

    op.create_table(
        'leads',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email_sent', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('email_sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['report_id'], ['optimization_reports.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_leads_email_created_at', 'leads', ['email', 'created_at'])
    op.create_index('ix_leads_report_id', 'leads', ['report_id'])


def downgrade() -> None:
    op.drop_index('ix_leads_report_id', table_name='leads')
    op.drop_index('ix_leads_email_created_at', table_name='leads')
    op.drop_table('leads')
    op.drop_index('ix_optimization_reports_monthly_savings', table_name='optimization_reports')
    op.drop_index('ix_optimization_reports_created_at', table_name='optimization_reports')
    op.drop_table('optimization_reports')
