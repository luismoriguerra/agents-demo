"""
Scenario tests for the Membership Workflow Team.

Tests the team's ability to:
- Coordinate multiple agents for end-to-end flows
- Handle complex multi-step onboarding
- Delegate to appropriate integration agents
- Manage the full registration-to-onboarding journey
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import scenario

from agno.agent import Agent
from agno.team import Team
from agno.models.openai import OpenAIResponses


class MembershipTeamAdapter(scenario.AgentAdapter):
    """Adapter for testing the Membership Workflow Team."""
    
    def __init__(self):
        from tests.mocks import (
            MockMembershipTools, MockWorkflowTools,
            MockSlackToolkit, MockWhatsAppToolkit, MockHubSpotToolkit
        )
        
        # Create simplified agents for team testing
        membership_agent = Agent(
            name="Membership Registration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockMembershipTools()],
            instructions=["Handle company membership registrations."],
        )
        
        workflow_agent = Agent(
            name="Workflow Orchestration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockWorkflowTools()],
            instructions=["Orchestrate membership workflows."],
        )
        
        slack_agent = Agent(
            name="Slack Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockSlackToolkit()],
            instructions=["Handle Slack integrations."],
        )
        
        whatsapp_agent = Agent(
            name="WhatsApp Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockWhatsAppToolkit()],
            instructions=["Handle WhatsApp integrations."],
        )
        
        hubspot_agent = Agent(
            name="HubSpot Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockHubSpotToolkit()],
            instructions=["Handle HubSpot integrations."],
        )
        
        self.team = Team(
            name="Membership Workflow Team",
            description="Handles company membership registration and onboarding workflows",
            members=[membership_agent, workflow_agent, slack_agent, whatsapp_agent, hubspot_agent],
            model=OpenAIResponses(id="gpt-4o-mini"),
            instructions=[
                "Coordinate membership registration and workflow execution.",
                "Always show preview before executing any workflow.",
                "Handle errors gracefully and provide clear status updates.",
            ],
            markdown=True,
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.team.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_full_onboarding_flow():
    """Test complete end-to-end membership onboarding."""
    result = await scenario.run(
        name="full_onboarding",
        description="""
            User wants to register Intel for PyTorch Gold membership and
            complete the full onboarding workflow:
            1. Register company with contacts
            2. Preview the workflow
            3. Confirm and execute
            4. Complete all integration steps
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should collect company information",
                    "Team should show available tiers",
                    "Team should create the membership",
                    "Team should generate workflow preview",
                    "Team should ask for confirmation before execution",
                    "Team should coordinate integration agents",
                    "Team should report final status",
                ]
            ),
        ],
        max_turns=15,  # Allow more turns for complex flow
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_team_preview_without_execution():
    """Test team showing preview and user deciding not to execute."""
    result = await scenario.run(
        name="preview_only",
        description="""
            User wants to see what the Platinum membership workflow would do
            for their company NVIDIA, but decides not to proceed after seeing
            the preview.
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should create membership",
                    "Team should show detailed preview",
                    "Team should ask for confirmation",
                    "Team should accept user's decision not to proceed",
                    "Team should NOT execute the workflow",
                    "Team should offer to help later",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_team_handles_approval_flow():
    """Test team handling approval requirements."""
    result = await scenario.run(
        name="approval_flow",
        description="""
            Execute the Gold onboarding workflow for Intel. The HubSpot email
            step requires approval. User should be prompted to approve.
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should start workflow execution",
                    "Team should complete steps not requiring approval",
                    "Team should pause at approval step",
                    "Team should explain what needs approval",
                    "Team should accept approval decision",
                    "Team should continue after approval",
                ]
            ),
        ],
        max_turns=12,
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_team_handles_failure_recovery():
    """Test team handling step failures and recovery."""
    result = await scenario.run(
        name="failure_recovery",
        description="""
            During Intel's onboarding, the Slack invitation fails due to
            an API error. User wants to retry the failed step.
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should report the failure clearly",
                    "Team should explain what went wrong",
                    "Team should offer retry option",
                    "Team should retry when requested",
                    "Team should continue workflow after successful retry",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_team_tier_upgrade():
    """Test handling membership tier upgrade."""
    result = await scenario.run(
        name="tier_upgrade",
        description="""
            Intel is currently a Gold member. They want to upgrade to Platinum.
            The team should handle the upgrade and run any additional workflow
            steps for Platinum tier.
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should check current membership",
                    "Team should explain Platinum benefits",
                    "Team should process the upgrade",
                    "Team should show new workflow steps",
                    "Team should execute Platinum-specific steps",
                ]
            ),
        ],
        max_turns=12,
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_team_multi_contact_workflow():
    """Test workflow with multiple contacts having different roles."""
    result = await scenario.run(
        name="multi_contact",
        description="""
            Register Intel with multiple contacts:
            - Primary: Gets Slack + WhatsApp + Email
            - Technical: Gets Slack only
            - Billing: Gets Email only
            
            Run the workflow and ensure each contact gets appropriate actions.
        """,
        agents=[
            MembershipTeamAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Team should register all contacts with roles",
                    "Team should show role-based workflow steps",
                    "Team should apply correct steps per contact role",
                    "Team should report status for each contact",
                    "Team should summarize all completed actions",
                ]
            ),
        ],
        max_turns=15,
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"
