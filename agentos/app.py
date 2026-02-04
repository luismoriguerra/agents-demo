"""
AgentOS Demo - Membership Workflow System

Prerequisites:
uv pip install -U fastapi uvicorn sqlalchemy pgvector psycopg openai mcp
"""

from agno.agent import Agent
from agno.db.postgres import PostgresDb
from agno.knowledge.knowledge import Knowledge
from agno.models.openai import OpenAIResponses
from agno.os import AgentOS
from agno.team import Team
from agno.tools.hackernews import HackerNewsTools
from agno.tools.mcp import MCPTools
from agno.vectordb.pgvector import PgVector
from dotenv import load_dotenv

# Import membership workflow tools
from tools import (
    MembershipTools,
    WorkflowTools,
    WorkflowRecoveryTools,
    ToolConfigResolver,
    SlackToolkit,
    WhatsAppToolkit,
    HubSpotToolkit,
)

load_dotenv()

# Database connection
db_url = "postgresql+psycopg://ai:ai@localhost:5532/ai"

# Create Postgres-backed memory store
db = PostgresDb(db_url=db_url)

# Create Postgres-backed vector store
vector_db = PgVector(
    db_url=db_url,
    table_name="agno_docs",
)
knowledge = Knowledge(
    name="Agno Docs",
    contents_db=db,
    vector_db=vector_db,
)

# ============================================================================
# Original Demo Agents
# ============================================================================

agno_agent = Agent(
    name="Agno Agent",
    model=OpenAIResponses(id="gpt-5.2"),
    tools=[MCPTools(transport="streamable-http", url="https://docs.agno.com/mcp")],
    db=db,
    update_memory_on_run=True,
    knowledge=knowledge,
    markdown=True,
)

simple_agent = Agent(
    name="Simple Agent",
    role="Simple agent",
    id="simple_agent",
    model=OpenAIResponses(id="gpt-5.2"),
    instructions=["You are a simple agent"],
    db=db,
    update_memory_on_run=True,
)

research_agent = Agent(
    name="Research Agent",
    role="Research agent",
    id="research_agent",
    model=OpenAIResponses(id="gpt-5.2"),
    instructions=["You are a research agent"],
    tools=[HackerNewsTools()],
    db=db,
    update_memory_on_run=True,
)

# Research Team
research_team = Team(
    name="Research Team",
    description="A team of agents that research the web",
    members=[research_agent, simple_agent],
    model=OpenAIResponses(id="gpt-5.2"),
    id="research_team",
    instructions=[
        "You are the lead researcher of a research team!",
    ],
    db=db,
    update_memory_on_run=True,
    add_datetime_to_context=True,
    markdown=True,
)

# ============================================================================
# Membership Workflow Agents
# ============================================================================

# 1. Slack Integration Agent
slack_agent = Agent(
    name="Slack Integration Agent",
    id="slack_agent",
    role="Slack integration specialist",
    model=OpenAIResponses(id="gpt-4"),
    tools=[SlackToolkit()],
    instructions=[
        "You manage Slack channel invitations for membership workflows.",
        "You can invite users to channels, verify their Slack accounts, and confirm membership.",
        "For preview mode, validate if the user can be invited without actually inviting them.",
        "Always report detailed status including any warnings or errors.",
    ],
    db=db,
    update_memory_on_run=True,
    markdown=True,
)

# 2. WhatsApp Integration Agent
whatsapp_agent = Agent(
    name="WhatsApp Integration Agent",
    id="whatsapp_agent",
    role="WhatsApp integration specialist",
    model=OpenAIResponses(id="gpt-4"),
    tools=[WhatsAppToolkit()],
    instructions=[
        "You manage WhatsApp group additions for membership workflows.",
        "You can add contacts to WhatsApp groups and send messages.",
        "For preview mode, verify phone numbers and group availability without making changes.",
        "Handle phone number validation and normalization.",
    ],
    db=db,
    update_memory_on_run=True,
    markdown=True,
)

# 3. HubSpot Integration Agent
hubspot_agent = Agent(
    name="HubSpot Integration Agent",
    id="hubspot_agent",
    role="HubSpot integration specialist",
    model=OpenAIResponses(id="gpt-4"),
    tools=[HubSpotToolkit()],
    instructions=[
        "You manage HubSpot email sequences and contact management.",
        "You can create contacts, send templated emails, and enroll contacts in sequences.",
        "For preview mode, validate contacts and templates without sending emails.",
        "Check for unsubscribe status and warn about contacts in other sequences.",
    ],
    db=db,
    update_memory_on_run=True,
    markdown=True,
)

# 4. Workflow Orchestration Agent
workflow_orchestration_agent = Agent(
    name="Workflow Orchestration Agent",
    id="workflow_orchestration_agent",
    role="Workflow orchestrator",
    model=OpenAIResponses(id="gpt-4"),
    tools=[
        WorkflowTools(),
        WorkflowRecoveryTools(),
    ],
    instructions=[
        "You orchestrate membership workflows based on tier definitions.",
        "When in PREVIEW mode: Generate a detailed preview of all actions without executing them.",
        "When in EXECUTE mode: Coordinate with integration agents to perform actual actions.",
        "Always validate prerequisites before each step.",
        "Track all step executions in the database.",
        "Handle workflow pausing for approvals and failures gracefully.",
        "Provide clear status updates on workflow progress.",
    ],
    db=db,
    update_memory_on_run=True,
    markdown=True,
)

# 5. Membership Registration Agent
membership_registration_agent = Agent(
    name="Membership Registration Agent",
    id="membership_registration_agent",
    role="Membership registration specialist",
    model=OpenAIResponses(id="gpt-4"),
    tools=[MembershipTools()],
    instructions=[
        "You handle company membership registrations to projects.",
        "Collect company information, contacts, and selected tier.",
        "Validate all data before creating the membership.",
        "After registration, trigger the workflow orchestration in preview mode first.",
        "Guide the user through confirmation before executing the workflow.",
        "Explain the membership tiers and their features clearly.",
    ],
    db=db,
    update_memory_on_run=True,
    markdown=True,
)

# Membership Workflow Team
membership_workflow_team = Team(
    name="Membership Workflow Team",
    description="A team that handles company membership registration and onboarding workflows",
    id="membership_workflow_team",
    members=[
        membership_registration_agent,
        workflow_orchestration_agent,
        slack_agent,
        whatsapp_agent,
        hubspot_agent,
    ],
    model=OpenAIResponses(id="gpt-4"),
    instructions=[
        "Coordinate membership registration and workflow execution.",
        "Always show preview before executing any workflow.",
        "Handle errors gracefully and provide clear status updates.",
        "Guide users through the membership registration process step by step.",
        "Delegate to the appropriate integration agent based on the step type.",
        "For Slack operations, delegate to the Slack Integration Agent.",
        "For WhatsApp operations, delegate to the WhatsApp Integration Agent.",
        "For HubSpot operations, delegate to the HubSpot Integration Agent.",
    ],
    db=db,
    update_memory_on_run=True,
    add_datetime_to_context=True,
    markdown=True,
)

# ============================================================================
# Create the AgentOS
# ============================================================================

agent_os = AgentOS(
    id="agentos-demo",
    agents=[
        agno_agent,
        membership_registration_agent,
        workflow_orchestration_agent,
        slack_agent,
        whatsapp_agent,
        hubspot_agent,
    ],
    teams=[
        research_team,
        membership_workflow_team,
    ],
)
app = agent_os.get_app()

# ============================================================================
# Add Membership Workflow API Routes
# ============================================================================

from api import membership_router, workflow_router, approval_router

app.include_router(membership_router)
app.include_router(workflow_router)
app.include_router(approval_router)


if __name__ == "__main__":
    agent_os.serve(app="app:app", reload=True)