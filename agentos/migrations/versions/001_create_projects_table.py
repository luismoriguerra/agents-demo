"""Create projects table

This is an example of an auto-generated migration.
When you run `alembic revision --autogenerate -m "message"`,
Alembic compares your models against the database and generates
similar code automatically.

Revision ID: 001
Revises:
Create Date: 2026-02-03

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Create the projects table.

    This migration was auto-generated from the Project model.
    Alembic detected the new model and created this table definition.
    """
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    """
    Drop the projects table.

    This reverses the upgrade operation.
    """
    op.drop_table("projects")
