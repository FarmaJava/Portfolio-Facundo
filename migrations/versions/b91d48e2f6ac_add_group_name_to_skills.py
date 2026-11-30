"""Add optional skill group name.

Revision ID: b91d48e2f6ac
Revises: a02661f96168
Create Date: 2026-11-30 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = 'b91d48e2f6ac'
down_revision = 'a02661f96168'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('skills', sa.Column('group_name', sa.String(length=100), nullable=True))

def downgrade():
    op.drop_column('skills', 'group_name')
