# How to Test

This guide covers testing strategies for the Membership Workflow System using the Scenario testing framework.

## Overview

We use [Scenario](https://docs.agno.com/integrations/testing/overview) for agent simulation testing. Scenario enables you to:

- Simulate conversations between agents and users
- Evaluate agent responses against defined criteria
- Test complex multi-turn interactions
- Judge agent behavior with AI-powered evaluation

## Setup

### Install Test Dependencies

```bash
# Install with test extras
uv sync --all-extras

# Or add manually
uv add pytest pytest-asyncio langwatch-scenario --optional test
```

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-xxx

# Optional - for test monitoring on LangWatch
LANGWATCH_API_KEY=xxx
```

## Running Tests

### All Tests

```bash
make test
# Or: uv run pytest tests/ -v
```

### Agent Scenario Tests Only

```bash
make test-agents
# Or: uv run pytest tests/ -v -m agent_test
```

### Specific Test File

```bash
uv run pytest tests/test_membership_agent.py -v
```

### Specific Test

```bash
uv run pytest tests/test_integration_agents.py::test_slack_channel_invitation -v
```

## Test Structure

```
tests/
├── __init__.py
├── conftest.py                 # Pytest fixtures & Scenario config
├── mocks.py                    # Mock toolkits for testing
├── test_membership_agent.py    # Membership registration tests
├── test_workflow_agent.py      # Workflow orchestration tests
├── test_integration_agents.py  # Slack/WhatsApp/HubSpot tests
└── test_membership_team.py     # Team coordination tests
```

## Writing Scenario Tests

### Basic Test Structure

```python
import pytest
import scenario
from agno.agent import Agent
from agno.models.openai import OpenAIResponses

class MyAgentAdapter(scenario.AgentAdapter):
    """Adapter wraps your agent for scenario testing."""
    
    def __init__(self):
        from tests.mocks import MockToolkit
        self.agent = Agent(
            name="My Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockToolkit()],
            instructions=["Your agent instructions"],
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.agent.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_my_scenario():
    result = await scenario.run(
        name="scenario_name",
        description="What the user is trying to accomplish",
        agents=[
            MyAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should do X",
                    "Agent should NOT do Y",
                    "Agent should respond with Z",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"
```

### Key Components

1. **AgentAdapter**: Wraps your agent for the scenario framework
2. **UserSimulatorAgent**: AI that simulates realistic user behavior
3. **JudgeAgent**: AI that evaluates if criteria are met

### Test Criteria Guidelines

Write criteria that are:
- **Specific**: "Agent should ask for email address" not "Agent should collect info"
- **Observable**: Based on what the agent says/does, not internal state
- **Independent**: Each criterion should be evaluable separately

Good criteria examples:
```python
criteria=[
    "Agent should validate the user's email format",
    "Agent should confirm the channel exists before inviting",
    "Agent should NOT send the invitation without confirmation",
    "Agent should report success with the channel name",
]
```

## Mock Toolkits

We use mock toolkits in tests to:
- Avoid real API calls
- Return predictable data
- Test edge cases

### Using Mocks

```python
from tests.mocks import MockSlackToolkit, MockMembershipTools

# In your adapter
self.agent = Agent(
    tools=[MockSlackToolkit(), MockMembershipTools()],
    ...
)
```

### Available Mocks

| Mock | Description |
|------|-------------|
| `MockMembershipTools` | PyTorch project, Gold/Platinum tiers, Intel company |
| `MockSlackToolkit` | User validation, channel operations |
| `MockWhatsAppToolkit` | Phone validation, group operations |
| `MockHubSpotToolkit` | Contact/email operations |
| `MockWorkflowTools` | Workflow definitions and previews |

### Creating Custom Mocks

```python
class MockMyToolkit(Toolkit):
    def __init__(self):
        super().__init__(name="my_toolkit")
        self.register(self.my_tool)
    
    def _internal_logic(self, param):
        """Internal method - not registered as a tool."""
        return {"result": param}
    
    @tool(description="Tool description")
    def my_tool(self, param: str) -> dict:
        # Use internal methods, not other registered tools
        return self._internal_logic(param)
```

**Important**: Don't call `self.other_tool()` from within a tool method. After registration, these become `Function` objects. Use private `_internal_*` methods instead.

## Test Result Interpretation

### Scenario Result

```python
result = await scenario.run(...)

# Check overall success
assert result.success

# Access detailed info
print(result.reasoning)        # Why it passed/failed
print(result.passed_criteria)  # List of passed criteria
print(result.failed_criteria)  # List of failed criteria
```

### Test Report

After running tests, you'll see:

```
=== Scenario Test Report ===
Total Scenarios: 5
Passed: 3
Failed: 2
Success Rate: 60.0%

1. test_name - PASSED
   Reasoning: The agent successfully...
   Passed Criteria: 5/5

2. test_name - FAILED
   Reasoning: The agent did not...
   Passed Criteria: 3/5
   Failed Criteria: 2
```

## Improving Test Pass Rates

### 1. Refine Agent Instructions

Make instructions more explicit:

```python
instructions=[
    # Bad: vague
    "Handle user requests",
    
    # Good: specific
    "When asked to preview an action, use preview_only=True and report what WOULD happen without executing",
]
```

### 2. Add Tool Usage Guidance

```python
instructions=[
    "Always validate the user first using validate_user before attempting to invite",
    "Always check if the channel exists using get_channel_info before inviting",
]
```

### 3. Adjust Test Criteria

Make criteria more realistic:

```python
criteria=[
    # Too strict
    "Agent must say exactly 'Invitation sent successfully'",
    
    # Better
    "Agent should confirm the invitation was sent",
]
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg17
        env:
          POSTGRES_DB: ai
          POSTGRES_USER: ai
          POSTGRES_PASSWORD: ai
        ports:
          - 5532:5432
    
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      
      - name: Install dependencies
        run: uv sync --all-extras
      
      - name: Run migrations
        run: uv run alembic upgrade head
      
      - name: Run tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: uv run pytest tests/ -v
```

## Debugging Failed Tests

### 1. Check Agent Output

Run with verbose scenario output to see the full conversation:

```python
result = await scenario.run(
    ...,
    config=scenario.ScenarioConfig(verbose=True),
)
```

### 2. Inspect Tool Calls

Add logging to your mock tools:

```python
@tool(description="...")
def my_tool(self, param: str) -> dict:
    print(f"my_tool called with: {param}")
    result = {...}
    print(f"my_tool returning: {result}")
    return result
```

### 3. Check LangWatch Dashboard

If you have `LANGWATCH_API_KEY` set, view detailed traces at:
https://app.langwatch.ai/
