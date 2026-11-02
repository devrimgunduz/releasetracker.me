"""store the filed GitHub issue's URL on the release

Revision ID: 0006_release_issue_url
Revises: 0005_codeberg_forge
Create Date: 2026-11-03 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_release_issue_url"
down_revision = "0005_codeberg_forge"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "releases",
        sa.Column("issue_url", sa.String(length=500), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("releases", "issue_url")
