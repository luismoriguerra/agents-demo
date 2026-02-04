"""
StepApproval model - Tracks human approval requests for workflow steps.
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.workflow_step_execution import WorkflowStepExecution


class ApprovalStatus(str, Enum):
    """Approval status values."""
    PENDING = "pending"      # Awaiting decision
    APPROVED = "approved"    # Approved by human
    REJECTED = "rejected"    # Rejected by human
    EXPIRED = "expired"      # Timed out without decision
    AUTO_APPROVED = "auto_approved"  # Auto-approved (e.g., retry scenario)


class StepApproval(Base):
    """
    Human approval request for a workflow step.
    
    Created when a step requires approval (based on WorkflowStep.requires_approval).
    Tracks the request, decision, and notification history.
    """

    __tablename__ = "step_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    step_execution_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_step_executions.id"), nullable=False)
    
    # Request info
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    requested_by: Mapped[str] = mapped_column(String(255), nullable=False)  # User ID or "system"
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Approval context (what the approver sees)
    approval_context: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # Example:
    # {
    #   "step_name": "Send Welcome Email",
    #   "step_type": "hubspot_email",
    #   "target_contact": {"name": "John Smith", "email": "john@intel.com"},
    #   "action_summary": "Send 'Gold Welcome' email template to john@intel.com",
    #   "warnings": ["Contact has unsubscribed from marketing emails"],
    #   "requires_reason": true
    # }
    
    # Decision info
    status: Mapped[str] = mapped_column(String(50), default=ApprovalStatus.PENDING.value)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # User ID who approved/rejected
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Why approved/rejected
    
    # Notification tracking
    notification_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    notification_channels: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)  # ["email", "slack"]
    reminder_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reminder_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    step_execution: Mapped["WorkflowStepExecution"] = relationship(
        "WorkflowStepExecution", back_populates="approval"
    )

    def __repr__(self) -> str:
        return f"<StepApproval(id={self.id}, step_execution_id={self.step_execution_id}, status='{self.status}')>"
