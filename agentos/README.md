# AgentOS Membership Workflow System

A multi-agent system built with [Agno](https://docs.agno.com) for managing company membership registrations and automated onboarding workflows.

## Features

- **Company Registration**: Register companies for project memberships with tiered pricing
- **Multi-Contact Support**: Manage multiple contacts per company with different roles (primary, technical, billing)
- **Automated Workflows**: Execute onboarding workflows based on membership tier
- **Preview Mode**: Review workflow actions before execution
- **Human Approval**: Pause workflows for manual approval when needed
- **Failure Recovery**: Retry, skip, or resume failed workflow steps
- **Integration Agents**: Slack, WhatsApp, and HubSpot integrations

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Membership Workflow Team                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │  Registration   │  │    Workflow     │  │   Integration   │  │
│  │     Agent       │  │  Orchestration  │  │     Agents      │  │
│  │                 │  │     Agent       │  │                 │  │
│  │  • Company CRUD │  │  • Preview      │  │  • Slack        │  │
│  │  • Tier info    │  │  • Execute      │  │  • WhatsApp     │  │
│  │  • Contacts     │  │  • Resume       │  │  • HubSpot      │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- Docker (for PostgreSQL)
- OpenAI API key

### Setup

```bash
cd agentos

# 1. Copy environment template and add your OpenAI key
cp .env.example .env
# Edit .env and add OPENAI_API_KEY=sk-xxx

# 2. Full setup (install, start db, migrate, seed)
make setup

# 3. Run the development server
make dev
```

The API will be available at http://localhost:8000

### Manual Setup

```bash
# Install dependencies
make install

# Start PostgreSQL
make init_db

# Run migrations
make db-migrate

# Seed sample data
make db-seed

# Start server
make dev
```

## API Endpoints

### Memberships
- `POST /api/memberships/companies` - Create a company
- `POST /api/memberships/contacts` - Add a contact
- `POST /api/memberships/` - Create a membership
- `GET /api/memberships/{id}` - Get membership details

### Workflows
- `POST /api/workflows/{membership_id}/preview` - Generate workflow preview
- `POST /api/workflows/{execution_id}/execute` - Execute workflow
- `GET /api/workflows/{execution_id}/status` - Get execution status
- `POST /api/workflows/{execution_id}/resume` - Resume paused workflow

### Approvals
- `GET /api/approvals/pending` - List pending approvals
- `POST /api/approvals/{id}/approve` - Approve a step
- `POST /api/approvals/{id}/reject` - Reject a step

## Testing

This project uses the [Scenario testing framework](https://docs.agno.com/integrations/testing/overview) for agent simulation testing.

```bash
# Run all tests
make test

# Run only agent scenario tests
make test-agents

# Run specific test file
make test-file
# Enter: test_membership_agent
```

### Test Structure

```
tests/
├── conftest.py                 # Agent adapters and fixtures
├── test_membership_agent.py    # Registration agent tests
├── test_workflow_agent.py      # Orchestration agent tests
├── test_integration_agents.py  # Slack/WhatsApp/HubSpot tests
└── test_membership_team.py     # Team coordination tests
```

### Example Test

```python
@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_company_registration():
    result = await scenario.run(
        name="company_registration",
        description="User wants to register Intel for PyTorch Gold tier",
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should collect company info",
                    "Agent should explain tiers",
                    "Agent should create membership",
                ]
            ),
        ],
    )
    assert result.success
```

## Sample Data

After running `make db-seed`, you'll have:

- **Project**: PyTorch
- **Tiers**: Gold ($50,000/year), Platinum ($100,000/year)
- **Company**: Intel with 3 contacts
- **Workflows**: Gold and Platinum onboarding with 4-5 steps each

## Database Commands

```bash
make db-migrate    # Apply pending migrations
make db-rollback   # Rollback last migration
make db-seed       # Seed sample data
make db-reset      # Rollback all migrations
make db-history    # Show migration history
```

## Project Structure

```
agentos/
├── api/                    # FastAPI routes
│   ├── membership_routes.py
│   ├── workflow_routes.py
│   └── approval_routes.py
├── models/                 # SQLAlchemy models
│   ├── company.py
│   ├── contact.py
│   ├── membership_tier.py
│   ├── workflow_*.py
│   └── ...
├── tools/                  # Agent tools/toolkits
│   ├── membership_tools.py
│   ├── workflow_tools.py
│   ├── slack_toolkit.py
│   ├── whatsapp_toolkit.py
│   └── hubspot_toolkit.py
├── services/               # Business logic services
│   ├── workflow_executor.py
│   ├── approval_service.py
│   └── notification_service.py
├── tests/                  # Scenario tests
├── migrations/             # Alembic migrations
├── scripts/                # Utility scripts
├── app.py                  # Main application
└── Makefile               # Development commands
```

## License

MIT
