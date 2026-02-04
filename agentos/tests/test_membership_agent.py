"""
Scenario tests for the Membership Registration Agent.

Tests the agent's ability to:
- Register companies for project memberships
- Explain membership tiers and features
- Collect and validate company information
- Handle incomplete or invalid input gracefully
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import scenario

from agno.agent import Agent
from agno.models.openai import OpenAIResponses


class MembershipAgentAdapter(scenario.AgentAdapter):
    """Adapter for testing the Membership Registration Agent."""
    
    def __init__(self):
        from tests.mocks import MockMembershipTools
        self.agent = Agent(
            name="Membership Registration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockMembershipTools()],
            instructions=[
                "You handle company membership registrations to projects.",
                "Collect company information, contacts, and selected tier.",
                "Validate all data before creating the membership.",
                "After registration, trigger the workflow orchestration in preview mode first.",
                "Guide the user through confirmation before executing the workflow.",
                "When asked about tiers, always use the get_available_tiers tool to get pricing information.",
                "PyTorch project has ID 1. Gold tier costs $50,000/year. Platinum tier costs $100,000/year.",
            ],
            markdown=True,
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.agent.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_company_registration_flow():
    """Test complete company registration for a membership tier."""
    result = await scenario.run(
        name="company_registration",
        description="""
            User wants to register Intel as a Gold member of the PyTorch project.
            They will provide company details and contact information.
        """,
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should ask for company name if not provided",
                    "Agent should explain available membership tiers",
                    "Agent should collect contact information (name, email, role)",
                    "Agent should confirm the registration details before finalizing",
                    "Agent should mention workflow preview after registration",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_tier_inquiry():
    """Test agent explaining membership tier benefits without registration."""
    result = await scenario.run(
        name="tier_inquiry",
        description="""
            User wants to understand the differences between Gold and Platinum 
            membership tiers for PyTorch. They are not ready to register yet.
        """,
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should explain Gold tier features",
                    "Agent should explain Platinum tier features",
                    "Agent should mention pricing differences",
                    "Agent should NOT try to force registration",
                    "Agent should offer to help when user is ready",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_incomplete_information_handling():
    """Test agent handling incomplete company information."""
    result = await scenario.run(
        name="incomplete_info",
        description="""
            User wants to register a company but only provides the company name.
            They forget to provide contact details initially.
        """,
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should politely ask for missing contact information",
                    "Agent should explain why contact information is needed",
                    "Agent should NOT proceed without required information",
                    "Agent should be patient and helpful",
                    "Agent should summarize collected information",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_multiple_contacts_registration():
    """Test registering a company with multiple contacts."""
    result = await scenario.run(
        name="multiple_contacts",
        description="""
            User wants to register Intel with three contacts:
            - Primary: John Smith (john.smith@intel.com)
            - Technical: Jane Doe (jane.doe@intel.com)
            - Billing: Bob Johnson (bob.johnson@intel.com)
        """,
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should accept multiple contacts",
                    "Agent should capture different contact roles",
                    "Agent should confirm all contacts before finalizing",
                    "Agent should explain how each role will be used in workflows",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_existing_company_lookup():
    """Test looking up an existing company's membership."""
    result = await scenario.run(
        name="existing_company_lookup",
        description="""
            User wants to check if Intel is already registered as a member of PyTorch
            and what tier they are currently on.
        """,
        agents=[
            MembershipAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should attempt to look up the company",
                    "Agent should report membership status if found",
                    "Agent should show tier information if member exists",
                    "Agent should offer registration if company not found",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"
