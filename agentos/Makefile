# ============================================
# Setup Commands
# ============================================

# Install all dependencies (including test deps)
install:
	uv sync --all-extras

# Install production dependencies only
install-prod:
	uv sync

# Run the development server
dev:
	fastapi dev app.py

# ============================================
# Database Commands
# ============================================

init_db:
	# Using Docker
	docker run -d \
	--name agno-postgres \
	-e POSTGRES_DB=ai \
	-e POSTGRES_USER=ai \
	-e POSTGRES_PASSWORD=ai \
	-p 5532:5432 \
	pgvector/pgvector:pg17

# ============================================
# Database Migration Commands (Alembic)
# ============================================

# Apply all pending migrations
db-migrate:
	uv run alembic upgrade head

# Rollback the last migration
db-rollback:
	uv run alembic downgrade -1

# Create a new auto-generated migration (detects model changes)
db-new:
	@read -p "Migration name: " name; \
	uv run alembic revision --autogenerate -m "$$name"

# Create an empty migration (for custom SQL)
db-new-empty:
	@read -p "Migration name: " name; \
	uv run alembic revision -m "$$name"

# Show migration history
db-history:
	uv run alembic history

# Show current migration version
db-current:
	uv run alembic current

# Rollback all migrations
db-reset:
	uv run alembic downgrade base

# ============================================
# Seed Data Commands
# ============================================

# Seed the database with sample data
db-seed:
	uv run python scripts/seed_data.py

# Full database setup (migrate + seed)
db-setup:
	uv run alembic upgrade head
	uv run python scripts/seed_data.py

# ============================================
# Testing Commands (Scenario Framework)
# ============================================

# Run all tests
test:
	uv run pytest tests/ -v

# Run only agent scenario tests
test-agents:
	uv run pytest tests/ -v -m agent_test

# Run tests with coverage
test-cov:
	uv run pytest tests/ -v --cov=. --cov-report=term-missing

# Run a specific test file
test-file:
	@read -p "Test file (e.g., test_membership_agent): " name; \
	uv run pytest tests/$$name.py -v

# Run tests in parallel (requires pytest-xdist)
test-parallel:
	uv run pytest tests/ -v -n auto

# ============================================
# Quick Start Commands
# ============================================

# Full setup: install deps, start db, migrate, seed
setup: install init_db
	@echo "Waiting for PostgreSQL to start..."
	@sleep 3
	$(MAKE) db-setup
	@echo "Setup complete! Run 'make dev' to start the server."

# Clean up docker container
clean:
	docker stop agno-postgres || true
	docker rm agno-postgres || true