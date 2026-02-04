"""
WorkflowStep model - Defines individual steps within a workflow.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.workflow_definition import WorkflowDefinition
    from models.workflow_step_execution import WorkflowStepExecution


class WorkflowStep(Base):
    """
    Individual step within a workflow definition.
    
    Each step has a type (slack_invite, whatsapp_add, hubspot_email, etc.),
    configuration, and approval/failure handling settings.
    
    Step types:
    - slack_invite: Invite contacts to a Slack channel
    - whatsapp_add: Add contacts to a WhatsApp group
    - hubspot_email: Send an email via HubSpot
    - hubspot_sequence: Enroll contacts in a HubSpot sequence
    
    Approval types:
    - none: No approval needed, auto-execute
    - always: Always requires human approval before execution
    - on_warning: Requires approval only if preview has warnings
    - on_first_run: Requires approval on first run, auto-approve on retries
    
    Failure handling:
    - pause: Pause workflow, wait for manual intervention
    - retry: Auto-retry up to max_retries
    - skip: Skip this step, continue workflow
    - abort: Abort entire workflow
    """

    __tablename__ = "workflow_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workflow_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_definitions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    step_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Step types: "slack_invite", "whatsapp_add", "hubspot_email", "hubspot_sequence"
    
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # Example config for each type:
    # slack_invite: {"channel_id": "C123...", "channel_name": "pytorch-members", "contact_roles": ["primary", "technical"]}
    # whatsapp_add: {"group_id": "...", "group_name": "PyTorch Partners", "contact_roles": ["primary"]}
    # hubspot_email: {"template_id": "...", "template_name": "Welcome", "contact_roles": ["primary", "technical", "billing"]}
    
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Retry configuration
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    retry_delay_seconds: Mapped[int] = mapped_column(Integer, default=60)  # Wait before retry
    
    # Approval Configuration
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    approval_type: Mapped[str] = mapped_column(String(50), default="none")
    # Approval types: "none", "always", "on_warning", "on_first_run"
    
    approval_roles: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)  # ["admin", "project_owner"]
    approval_timeout_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # Auto-reject after timeout
    
    # Failure handling
    on_failure: Mapped[str] = mapped_column(String(50), default="pause")
    # "pause", "retry", "skip", "abort"
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    workflow: Mapped["WorkflowDefinition"] = relationship("WorkflowDefinition", back_populates="steps")
    executions: Mapped[List["WorkflowStepExecution"]] = relationship(
        "WorkflowStepExecution", back_populates="step"
    )

    def __repr__(self) -> str:
        return f"<WorkflowStep(id={self.id}, name='{self.name}', type='{self.step_type}', order={self.order})>"
