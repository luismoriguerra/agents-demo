"""
Scenario tests for the Workflow Orchestration Agent.

Tests the agent's ability to:
- Generate workflow previews
- Execute workflows with proper coordination
- Handle workflow failures and pauses
- Resume paused workflows
- Manage approval requests
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import scenario

from agno.agent import Agent
from agno.models.openai import OpenAIResponses


class WorkflowAgentAdapter(scenario.AgentAdapter):
    """Adapter for testing the Workflow Orchestration Agent."""
    
    def __init__(self):
        from tests.mocks import MockWorkflowTools
        self.agent = Agent(
            name="Workflow Orchestration Agent",
            model=OpenAIResponses(id="gpt-4o-mini"),
            tools=[MockWorkflowTools()],
            instructions=[
                "You orchestrate membership workflows based on tier definitions.",
                "When in PREVIEW mode: Generate a detailed preview of all actions without executing them.",
                "When in EXECUTE mode: Coordinate with integration agents to perform actual actions.",
                "Always validate prerequisites before each step.",
                "Handle workflow pausing for approvals and failures gracefully.",
                "Always list ALL workflow steps when showing preview. Clearly indicate which steps require approval.",
                "Ask for explicit confirmation before executing any workflow.",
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
async def test_workflow_preview_generation():
    """Test generating a workflow preview without execution."""
    result = await scenario.run(
        name="workflow_preview",
        description="""
            User has just registered Intel for PyTorch Gold membership.
            They want to see a preview of what the onboarding workflow will do
            before actually executing it.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should list all workflow steps",
                    "Agent should show what will happen in each step",
                    "Agent should indicate which steps require approval",
                    "Agent should NOT actually execute any actions",
                    "Agent should ask for confirmation before execution",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_workflow_execution_confirmation():
    """Test workflow execution after user confirmation."""
    result = await scenario.run(
        name="workflow_execution",
        description="""
            User has reviewed the workflow preview and wants to proceed with
            executing the Gold membership onboarding workflow for Intel.
            They explicitly confirm they want to proceed.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should confirm user wants to proceed",
                    "Agent should start workflow execution",
                    "Agent should report progress on each step",
                    "Agent should handle any errors gracefully",
                    "Agent should report final status when complete",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_workflow_status_check():
    """Test checking the status of an ongoing workflow."""
    result = await scenario.run(
        name="workflow_status",
        description="""
            User wants to check the status of the Intel onboarding workflow.
            Some steps have completed, some are pending, and one is awaiting approval.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should retrieve current workflow status",
                    "Agent should show completed steps with checkmarks",
                    "Agent should show pending steps",
                    "Agent should highlight steps waiting for approval",
                    "Agent should offer options for next actions",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_resume_paused_workflow():
    """Test resuming a workflow that was paused for approval."""
    result = await scenario.run(
        name="resume_workflow",
        description="""
            The Intel onboarding workflow was paused because the HubSpot email
            step requires approval. User wants to approve and resume the workflow.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should show why workflow is paused",
                    "Agent should explain what approval is needed",
                    "Agent should accept approval from user",
                    "Agent should resume workflow after approval",
                    "Agent should continue with remaining steps",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_retry_failed_step():
    """Test retrying a failed workflow step."""
    result = await scenario.run(
        name="retry_failed_step",
        description="""
            The Slack invitation step failed for Intel onboarding due to a 
            temporary API error. User wants to retry just that step.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should explain why the step failed",
                    "Agent should offer retry option",
                    "Agent should retry only the failed step",
                    "Agent should report success or failure of retry",
                    "Agent should continue workflow if retry succeeds",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"


@pytest.mark.agent_test
@pytest.mark.asyncio
async def test_skip_failed_step():
    """Test skipping a non-required failed step."""
    result = await scenario.run(
        name="skip_failed_step",
        description="""
            The WhatsApp group addition failed for Intel onboarding.
            This step is optional. User wants to skip it and continue.
        """,
        agents=[
            WorkflowAgentAdapter(),
            scenario.UserSimulatorAgent(),
            scenario.JudgeAgent(
                criteria=[
                    "Agent should confirm the step is optional",
                    "Agent should allow skipping",
                    "Agent should mark step as skipped",
                    "Agent should continue with remaining steps",
                    "Agent should note the skipped step in final summary",
                ]
            ),
        ],
    )
    
    assert result.success, f"Scenario failed: {result.reasoning}"
