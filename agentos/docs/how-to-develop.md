# How to Develop

This guide covers the development workflow for the Membership Workflow System.

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- Docker (for PostgreSQL)
- OpenAI API key

## Initial Setup

### 1. Clone and Install

```bash
cd agentos

# Install all dependencies including dev/test
make install
# Or: uv sync --all-extras
```

### 2. Environment Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your OpenAI API key
OPENAI_API_KEY=sk-xxx
```

### 3. Database Setup

```bash
# Start PostgreSQL with pgvector
make init_db

# Run migrations
make db-migrate

# Seed sample data
make db-seed
```

### 4. Start Development Server

```bash
make dev
# Server runs at http://localhost:8000
```

## Project Structure

```
agentos/
├── api/                    # FastAPI route handlers
│   ├── membership_routes.py
│   ├── workflow_routes.py
│   └── approval_routes.py
├── models/                 # SQLAlchemy ORM models
│   ├── base.py            # Base model class
│   ├── company.py
│   ├── contact.py
│   ├── membership_tier.py
│   ├── project.py
│   ├── project_tool_config.py
│   ├── company_membership.py
│   ├── workflow_definition.py
│   ├── workflow_step.py
│   ├── workflow_execution.py
│   ├── workflow_step_execution.py
│   └── step_approval.py
├── tools/                  # Agent toolkits
│   ├── membership_tools.py
│   ├── workflow_tools.py
│   ├── workflow_recovery_tools.py
│   ├── tool_config_resolver.py
│   ├── slack_toolkit.py
│   ├── whatsapp_toolkit.py
│   └── hubspot_toolkit.py
├── services/               # Business logic services
│   ├── workflow_executor.py
│   ├── approval_service.py
│   └── notification_service.py
├── migrations/             # Alembic database migrations
├── tests/                  # Scenario tests
├── scripts/                # Utility scripts
├── app.py                  # Main application entry point
└── Makefile               # Development commands
```

## Adding New Features

### Creating a New Agent

1. Define the agent in `app.py`:

```python
from agno.agent import Agent
from agno.models.openai import OpenAIResponses

my_agent = Agent(
    name="My Agent",
    id="my_agent",
    role="Agent role description",
    model=OpenAIResponses(id="gpt-4o-mini"),
    tools=[MyToolkit()],
    instructions=[
        "Instruction 1",
        "Instruction 2",
    ],
    db=db,
    markdown=True,
)
```

2. Add to AgentOS:

```python
agent_os = AgentOS(
    id="agentos-demo",
    agents=[..., my_agent],
)
```

### Creating a New Toolkit

1. Create a new file in `tools/`:

```python
from agno.tools import Toolkit, tool

class MyToolkit(Toolkit):
    def __init__(self):
        super().__init__(name="my_toolkit")
        self.register(self.my_tool)
    
    @tool(description="Description of what this tool does")
    def my_tool(self, param1: str, param2: int = 10) -> dict:
        """
        Detailed docstring.
        
        Args:
            param1: Description
            param2: Description with default
            
        Returns:
            Result dictionary
        """
        return {"result": "success"}
```

2. Export in `tools/__init__.py`:

```python
from tools.my_toolkit import MyToolkit
```

### Creating a New Model

1. Create model file in `models/`:

```python
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from models.base import Base

class MyModel(Base):
    __tablename__ = "my_models"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime)
    
    # Relationships
    parent_id = Column(Integer, ForeignKey("parents.id"))
    parent = relationship("Parent", back_populates="children")
```

2. Export in `models/__init__.py`

3. Create migration:

```bash
make db-new
# Enter migration name
```

4. Apply migration:

```bash
make db-migrate
```

### Adding API Endpoints

1. Create or edit route file in `api/`:

```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/myroute", tags=["My Route"])

class MyRequest(BaseModel):
    field1: str
    field2: int

@router.post("/")
async def create_item(request: MyRequest):
    return {"id": 1, "status": "created"}
```

2. Include router in `app.py`:

```python
from api import my_router
app.include_router(my_router)
```

## Development Commands

| Command | Description |
|---------|-------------|
| `make dev` | Start development server |
| `make install` | Install all dependencies |
| `make test` | Run all tests |
| `make db-migrate` | Apply database migrations |
| `make db-rollback` | Rollback last migration |
| `make db-new` | Create new migration |
| `make db-seed` | Seed sample data |

## Code Style

- Use type hints for all function parameters and returns
- Add docstrings to all public functions and classes
- Follow PEP 8 naming conventions
- Use `datetime.now(timezone.utc)` instead of `datetime.utcnow()`

## Debugging

### Enable Debug Mode

In your agent definition:

```python
agent = Agent(
    ...,
    debug_mode=True,
)
```

### View Agent Memory

The agent's memory is stored in PostgreSQL. Query the `agent_memory` table to inspect conversation history.

### API Documentation

Access the auto-generated API docs at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
