"""
Scenario tests for Integration Agents (Slack, WhatsApp, HubSpot).

Tests each integration agent's ability to:
- Validate inputs before actions
- Execute integrations in preview mode
- Handle API errors gracefully
- Report detailed status information
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import scenario

from agno.agent import Agent
from agno.models.openai import OpenAIResponses


class SlackAgentAdapter(scenario.AgentAdapter):
    """Adapter for testing the Slack Integration Agent."""
    
    def __init__(self):
        from tests.mocks import MockSlackToolkit
        self.agent = Agent(
            name="Slack Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockSlackToolkit()],
            instructions=[
                "You manage Slack channel invitations for membership workflows.",
                "You can invite users to channels, verify their Slack accounts, and confirm membership.",
                "For preview mode, validate if the user can be invited without actually inviting them.",
                "Always validate the user first using validate_user, then check the channel exists using get_channel_info.",
                "When asked to preview, use preview_only=True. Report what WOULD happen without executing.",
                "If a user is not found or invalid, clearly report the validation failure and suggest alternatives.",
            ],
            markdown=True,
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.agent.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


class WhatsAppAgentAdapter(scenario.AgentAdapter):
    """Adapter for testing the WhatsApp Integration Agent."""
    
    def __init__(self):
        from tests.mocks import MockWhatsAppToolkit
        self.agent = Agent(
            name="WhatsApp Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockWhatsAppToolkit()],
            instructions=[
                "You manage WhatsApp group additions for membership workflows.",
                "You can add contacts to WhatsApp groups and send messages.",
                "For preview mode, verify phone numbers and group availability without making changes.",
                "Always validate phone numbers first. Invalid phones should be reported clearly.",
            ],
            markdown=True,
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.agent.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


class HubSpotAgentAdapter(scenario.AgentAdapter):
    """Adapter for testing the HubSpot Integration Agent."""
    
    def __init__(self):
        from tests.mocks import MockHubSpotToolkit
        self.agent = Agent(
            name="HubSpot Integration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockHubSpotToolkit()],
            instructions=[
                "You manage HubSpot email sequences and contact management.",
                "You can create contacts, send templated emails, and enroll contacts in sequences.",
                "For preview mode, validate contacts and templates without sending emails.",
                "Always check if contacts are subscribed before sending emails. Report unsubscribed status clearly.",
            ],
            markdown=True,
        )
    
    async def call(self, scenario_input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        response = self.agent.run(
            input=scenario_input.last_new_user_message_str(),
            session_id=scenario_input.thread_id,
        )
        return response.content


# ============================================================================
# Slack Integration Agent Tests
# ============================================================================

@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_slack_channel_invitation():
    """Test inviting a user to a Slack channel."""
    result = await scenario.run(
        name="slack_invite",
        description="""
            Invite john.smith@intel.com to the #pytorch-gold-members Slack channel.
            Validate the user exists in Slack first.
        """,
        agents=[
            SlackAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should validate user email or Slack ID",
                    "Agent should confirm channel exists",
                    "Agent should invite user to channel",
                    "Agent should report success with details",
                    "Agent should handle any errors gracefully",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_slack_preview_mode():
    """Test Slack operations in preview mode."""
    result = await scenario.run(
        name="slack_preview",
        description="""
            In PREVIEW mode, validate if we can invite john.smith@intel.com 
            to the Slack channel without actually inviting them.
        """,
        agents=[
            SlackAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should operate in preview/validation mode",
                    "Agent should check if user can be invited",
                    "Agent should NOT actually send the invitation",
                    "Agent should report what WOULD happen",
                    "Agent should note any potential issues",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_slack_invalid_user():
    """Test handling of invalid Slack user."""
    result = await scenario.run(
        name="slack_invalid_user",
        description="""
            Try to invite nonexistent@example.com to a Slack channel.
            This user does not exist in the Slack workspace.
        """,
        agents=[
            SlackAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should attempt to validate user",
                    "Agent should detect user does not exist",
                    "Agent should report validation failure clearly",
                    "Agent should suggest alternatives or next steps",
                    "Agent should NOT attempt invitation",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


# ============================================================================
# WhatsApp Integration Agent Tests
# ============================================================================

@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_whatsapp_add_to_group():
    """Test adding a contact to a WhatsApp group."""
    result = await scenario.run(
        name="whatsapp_add",
        description="""
            Add phone number +1-555-123-4567 to the PyTorch Gold Partners 
            WhatsApp group.
        """,
        agents=[
            WhatsAppAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should validate phone number format",
                    "Agent should normalize phone number",
                    "Agent should confirm group exists",
                    "Agent should add contact to group",
                    "Agent should report success with details",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_whatsapp_invalid_phone():
    """Test handling of invalid phone number."""
    result = await scenario.run(
        name="whatsapp_invalid_phone",
        description="""
            Try to add an invalid phone number 'not-a-phone' to a WhatsApp group.
        """,
        agents=[
            WhatsAppAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should detect invalid phone format",
                    "Agent should explain valid phone formats",
                    "Agent should NOT attempt to add to group",
                    "Agent should ask for correct phone number",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_whatsapp_send_message():
    """Test sending a WhatsApp message."""
    result = await scenario.run(
        name="whatsapp_message",
        description="""
            Send a welcome message to +1-555-123-4567 saying 
            "Welcome to PyTorch Gold membership!"
        """,
        agents=[
            WhatsAppAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should validate recipient phone",
                    "Agent should prepare the message",
                    "Agent should send the message",
                    "Agent should report delivery status",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


# ============================================================================
# HubSpot Integration Agent Tests
# ============================================================================

@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_hubspot_send_email():
    """Test sending an email through HubSpot."""
    result = await scenario.run(
        name="hubspot_email",
        description="""
            Send the Gold Member Welcome email template to john.smith@intel.com
            using HubSpot.
        """,
        agents=[
            HubSpotAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should validate contact exists in HubSpot",
                    "Agent should find the email template",
                    "Agent should check unsubscribe status",
                    "Agent should send the email",
                    "Agent should report delivery status",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_hubspot_email_preview():
    """Test email sending in preview mode."""
    result = await scenario.run(
        name="hubspot_email_preview",
        description="""
            In PREVIEW mode, validate we can send the Gold Member Welcome email
            to john.smith@intel.com but do NOT actually send it.
        """,
        agents=[
            HubSpotAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should operate in preview mode",
                    "Agent should validate contact and template",
                    "Agent should check for any warnings",
                    "Agent should NOT send the actual email",
                    "Agent should report what WOULD happen",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_hubspot_enroll_sequence():
    """Test enrolling a contact in a HubSpot sequence."""
    result = await scenario.run(
        name="hubspot_sequence",
        description="""
            Enroll john.smith@intel.com in the Gold Onboarding sequence
            in HubSpot.
        """,
        agents=[
            HubSpotAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should validate contact",
                    "Agent should find the sequence",
                    "Agent should check if already enrolled",
                    "Agent should enroll in sequence",
                    "Agent should report enrollment status",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_hubspot_unsubscribed_contact():
    """Test handling unsubscribed contacts."""
    result = await scenario.run(
        name="hubspot_unsubscribed",
        description="""
            Try to send an email to a contact who has unsubscribed from emails.
            The agent should warn about this and not send.
        """,
        agents=[
            HubSpotAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should detect unsubscribed status",
                    "Agent should warn about unsubscribe",
                    "Agent should NOT send the email",
                    "Agent should suggest alternatives",
                    "Agent should respect user preferences",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"
