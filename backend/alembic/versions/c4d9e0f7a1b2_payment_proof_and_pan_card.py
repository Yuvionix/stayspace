"""add payment proof and pan card document type

Revision ID: c4d9e0f7a1b2
Revises: b8cbeb6c0b0e
"""

from alembic import op
import sqlalchemy as sa


revision = "c4d9e0f7a1b2"
down_revision = "b8cbeb6c0b0e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE documenttype ADD VALUE IF NOT EXISTS 'pan_card'")
    op.add_column("rent_payments", sa.Column("proof_path", sa.String(length=500), nullable=True))
    op.add_column("rent_payments", sa.Column("proof_filename", sa.String(length=255), nullable=True))
    op.add_column("rent_payments", sa.Column("proof_content_type", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("rent_payments", "proof_content_type")
    op.drop_column("rent_payments", "proof_filename")
    op.drop_column("rent_payments", "proof_path")
