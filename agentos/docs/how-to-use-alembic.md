# How to Use Alembic Migrations

This guide explains how to manage database migrations in the AgentOS project using Alembic.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Reference](#quick-reference)
- [Creating Migrations](#creating-migrations)
  - [Auto-generated Migrations](#auto-generated-migrations)
  - [Custom SQL Migrations](#custom-sql-migrations)
- [Running Migrations](#running-migrations)
- [Rollback Migrations](#rollback-migrations)
- [Common Workflows](#common-workflows)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

1. **Start the PostgreSQL database:**

   ```bash
   make init_db
   ```

   This starts a Docker container with PostgreSQL + pgvector on port 5532.

2. **Install dependencies:**

   ```bash
   uv sync
   ```

---

## Quick Reference

| Command | Description |
|---------|-------------|
| `make db-migrate` | Apply all pending migrations |
| `make db-rollback` | Rollback the last migration |
| `make db-new` | Create auto-generated migration |
| `make db-new-empty` | Create empty migration for custom SQL |
| `make db-history` | Show migration history |
| `make db-current` | Show current database version |
| `make db-reset` | Rollback all migrations |

---

## Creating Migrations

### Auto-generated Migrations

Use auto-generated migrations when you modify SQLAlchemy models. Alembic compares your models against the database and generates the migration automatically.

#### Step 1: Modify or Create a Model

Edit a model in the `models/` directory. For example, add a new column to `Project`:

```python
# models/project.py
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="active")  # NEW COLUMN
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

#### Step 2: Generate the Migration

```bash
make db-new
# Enter migration name: add status to projects
```

This creates a file like `migrations/versions/abc123_add_status_to_projects.py`:

```python
def upgrade() -> None:
    op.add_column('projects', sa.Column('status', sa.String(50), nullable=True))

def downgrade() -> None:
    op.drop_column('projects', 'status')
```

#### Step 3: Review and Apply

Always review the generated migration before applying:

```bash
# Review the file in migrations/versions/
# Then apply:
make db-migrate
```

---

### Custom SQL Migrations

Use custom SQL migrations for operations that auto-generate cannot detect:

- PostgreSQL extensions (pgvector, pg_trgm, etc.)
- Custom indexes
- Triggers and functions
- Data migrations
- Views and materialized views

#### Step 1: Create an Empty Migration

```bash
make db-new-empty
# Enter migration name: add search index
```

#### Step 2: Write Custom SQL

Edit the generated file:

```python
# migrations/versions/xxx_add_search_index.py

def upgrade() -> None:
    # Create a GIN index for full-text search
    op.execute("""
        CREATE INDEX idx_projects_name_search
        ON projects
        USING gin(to_tsvector('english', name))
    """)

    # Create a partial index
    op.execute("""
        CREATE INDEX idx_active_projects
        ON projects(created_at)
        WHERE status = 'active'
    """)

def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_active_projects")
    op.execute("DROP INDEX IF EXISTS idx_projects_name_search")
```

#### Step 3: Apply the Migration

```bash
make db-migrate
```

---

## Running Migrations

### Apply All Pending Migrations

```bash
make db-migrate
```

### Apply to a Specific Version

```bash
uv run alembic upgrade <revision_id>
# Example:
uv run alembic upgrade 002
```

### Check Current Version

```bash
make db-current
```

### View Migration History

```bash
make db-history
```

Output example:
```
002 -> 003 (head), add search index
001 -> 002, add custom indexes
<base> -> 001, create projects table
```

---

## Rollback Migrations

### Rollback Last Migration

```bash
make db-rollback
```

### Rollback Multiple Migrations

```bash
# Rollback 3 migrations
uv run alembic downgrade -3
```

### Rollback to Specific Version

```bash
uv run alembic downgrade 001
```

### Rollback All Migrations

```bash
make db-reset
```

---

## Common Workflows

### Workflow 1: Adding a New Table

1. Create a new model file:

   ```python
   # models/task.py
   from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
   from models.base import Base
   from datetime import datetime

   class Task(Base):
       __tablename__ = "tasks"

       id = Column(Integer, primary_key=True)
       title = Column(String(255), nullable=False)
       project_id = Column(Integer, ForeignKey("projects.id"))
       created_at = Column(DateTime, default=datetime.utcnow)
   ```

2. Register in `models/__init__.py`:

   ```python
   from models.base import Base
   from models.project import Project
   from models.task import Task  # Add this

   __all__ = ["Base", "Project", "Task"]
   ```

3. Generate and apply:

   ```bash
   make db-new
   # Enter: create tasks table
   make db-migrate
   ```

### Workflow 2: Adding pgvector for Embeddings

1. Create empty migration:

   ```bash
   make db-new-empty
   # Enter: add embeddings support
   ```

2. Add custom SQL:

   ```python
   def upgrade() -> None:
       # Enable pgvector extension
       op.execute("CREATE EXTENSION IF NOT EXISTS vector")

       # Add embedding column to projects
       op.execute("""
           ALTER TABLE projects
           ADD COLUMN embedding vector(1536)
       """)

       # Create index for similarity search
       op.execute("""
           CREATE INDEX idx_projects_embedding
           ON projects
           USING ivfflat (embedding vector_cosine_ops)
           WITH (lists = 100)
       """)

   def downgrade() -> None:
       op.execute("DROP INDEX IF EXISTS idx_projects_embedding")
       op.execute("ALTER TABLE projects DROP COLUMN IF EXISTS embedding")
   ```

3. Apply:

   ```bash
   make db-migrate
   ```

### Workflow 3: Data Migration

1. Create empty migration:

   ```bash
   make db-new-empty
   # Enter: migrate status values
   ```

2. Write data migration:

   ```python
   from alembic import op
   from sqlalchemy import text

   def upgrade() -> None:
       # Get connection
       conn = op.get_bind()

       # Update old status values to new format
       conn.execute(text("""
           UPDATE projects
           SET status = 'active'
           WHERE status IS NULL OR status = ''
       """))

       conn.execute(text("""
           UPDATE projects
           SET status = 'archived'
           WHERE status = 'deleted'
       """))

   def downgrade() -> None:
       conn = op.get_bind()
       conn.execute(text("""
           UPDATE projects
           SET status = 'deleted'
           WHERE status = 'archived'
       """))
   ```

---

## Best Practices

### 1. Always Review Auto-generated Migrations

Auto-generate is helpful but not perfect. Always review before applying:

```bash
# After running make db-new, check the file:
cat migrations/versions/*_your_migration_name.py
```

### 2. Write Downgrades

Always implement the `downgrade()` function. This allows rollbacks in case of issues.

### 3. Test Migrations Locally First

```bash
# Apply migration
make db-migrate

# Test your application
make dev

# If issues, rollback
make db-rollback
```

### 4. Keep Migrations Small

One migration should do one thing. Instead of:
- "add users table and tasks table and indexes"

Create separate migrations:
- "create users table"
- "create tasks table"
- "add performance indexes"

### 5. Never Edit Applied Migrations

Once a migration has been applied (especially in production), never edit it. Create a new migration to fix issues.

### 6. Use Descriptive Names

```bash
# Good
make db-new
# Enter: add email verification fields to users

# Bad
make db-new
# Enter: update users
```

---

## Troubleshooting

### "Target database is not up to date"

Your database is behind the latest migration:

```bash
make db-migrate
```

### "Can't locate revision"

The migration file is missing or corrupted:

```bash
# Check current state
make db-current

# Check history
make db-history

# If needed, stamp to a known good version
uv run alembic stamp <revision_id>
```

### "Relation already exists"

The table/index already exists in the database:

1. Check if migration was partially applied
2. Either drop the existing object manually, or
3. Stamp the migration as complete:

   ```bash
   uv run alembic stamp head
   ```

### Auto-generate Doesn't Detect Changes

Ensure your model is imported in `models/__init__.py`:

```python
from models.base import Base
from models.project import Project
from models.your_new_model import YourNewModel  # Don't forget this!

__all__ = ["Base", "Project", "YourNewModel"]
```

### Connection Refused

Make sure PostgreSQL is running:

```bash
# Start the database
make init_db

# Check if container is running
docker ps | grep agno-postgres
```

---

## Project Structure

```
agentos/
├── alembic.ini                 # Alembic configuration
├── migrations/
│   ├── env.py                  # Migration environment
│   ├── script.py.mako          # Template for new migrations
│   └── versions/               # All migration files
│       ├── 001_create_projects_table.py
│       └── 002_add_custom_indexes.py
├── models/
│   ├── __init__.py             # Exports all models
│   ├── base.py                 # SQLAlchemy Base class
│   └── project.py              # Project model
└── Makefile                    # Migration commands
```

---

## Additional Resources

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
