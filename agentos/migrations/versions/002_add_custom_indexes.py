"""Add custom indexes and extensions

This is an example of a custom SQL migration.
Use this approach when you need to:
- Create PostgreSQL extensions (like pgvector)
- Add custom indexes
- Create triggers or functions
- Run data migrations
- Execute any raw SQL that auto-generate can't detect

Revision ID: 002
Revises: 001
Create Date: 2026-02-03

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Add custom PostgreSQL features using raw SQL.

    This demonstrates various custom SQL operations:
    1. Creating a PostgreSQL extension
    2. Adding a custom index
    3. Creating a trigger function
    4. Attaching the trigger to a table
    """

    # Create pgvector extension (for AI/ML embedding storage)
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Create a custom index on the name column
    op.execute("CREATE INDEX IF NOT EXISTS idx_projects_name ON projects(name)")

    # Create a trigger function to auto-update the updated_at column
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)

    # Attach the trigger to the projects table
    op.execute("""
        DROP TRIGGER IF EXISTS trigger_update_projects_updated_at ON projects;
        CREATE TRIGGER trigger_update_projects_updated_at
            BEFORE UPDATE ON projects
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column()
    """)


def downgrade() -> None:
    """
    Reverse all custom SQL operations.

    Important: Always implement downgrade to allow rollbacks!
    """

    # Drop the trigger first
    op.execute("DROP TRIGGER IF EXISTS trigger_update_projects_updated_at ON projects")

    # Drop the function
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column")

    # Drop the custom index
    op.execute("DROP INDEX IF EXISTS idx_projects_name")

    # Note: We don't drop the vector extension as other tables might use it
    # If you need to drop it: op.execute("DROP EXTENSION IF EXISTS vector")
