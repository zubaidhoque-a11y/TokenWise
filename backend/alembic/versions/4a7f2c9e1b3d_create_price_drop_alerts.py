"""Create price_drop_alerts table

Revision ID: 4a7f2c9e1b3d
Revises: 324aeca698ee
Create Date: 2026-12-21 21:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4a7f2c9e1b3d'
down_revision: Union[str, None] = '324aeca698ee'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'price_drop_alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('monthly_savings', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['report_id'], ['optimization_reports.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_price_drop_alerts_email_created_at', 'price_drop_alerts', ['email', 'created_at'])
    op.create_index('ix_price_drop_alerts_report_id', 'price_drop_alerts', ['report_id'])


def downgrade() -> None:
    op.drop_index('ix_price_drop_alerts_report_id', table_name='price_drop_alerts')
    op.drop_index('ix_price_drop_alerts_email_created_at', table_name='price_drop_alerts')
    op.drop_table('price_drop_alerts')
