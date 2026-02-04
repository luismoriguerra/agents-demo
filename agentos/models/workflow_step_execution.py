"""
WorkflowStepExecution model - Tracks individual step executions.
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.contact import Contact
    from models.step_approval import StepApproval
    from models.workflow_execution import WorkflowExecution
    from models.workflow_step import WorkflowStep


class StepExecutionStatus(str, Enum):
    """Step execution status values."""
    PREVIEW = "preview"                    # Preview generated
    PENDING = "pending"                    # Waiting to execute
    AWAITING_APPROVAL = "awaiting_approval"  # Needs human approval
    APPROVED = "approved"                  # Approved, ready to execute
    REJECTED = "rejected"                  # Approval rejected
    RUNNING = "running"                    # Currently executing
    SUCCESS = "success"                    # Completed successfully
    FAILED = "failed"                      # Failed (may retry)
    RETRYING = "retrying"                  # Retry in progress
    SKIPPED = "skipped"                    # Skipped (optional step or manual skip)
    CANCELLED = "cancelled"                # Cancelled by user


class WorkflowStepExecution(Base):
    """
    Execution instance of a workflow step.
    
    Tracks the status, preview/actual results, retry attempts, and errors.
    Each step execution is for a specific contact (or null for group operations).
    """

    __tablename__ = "workflow_step_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    execution_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_executions.id"), nullable=False)
    step_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_steps.id"), nullable=False)
    contact_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("contacts.id"), nullable=True)
    
    status: Mapped[str] = mapped_column(String(50), nullable=False, default=StepExecutionStatus.PENDING.value)
    is_preview: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Preview data
    preview_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    # Example: {"action": "invite_to_slack", "target": "john@intel.com", "channel": "#pytorch-members", "would_succeed": true}
    
    # Execution data
    actual_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Retry tracking
    retry_attempt: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "SLACK_USER_NOT_FOUND"
    error_history: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    # Example: [{"attempt": 1, "error": "Rate limited", "timestamp": "...", "will_retry": true}]

    # Relationships
    execution: Mapped["WorkflowExecution"] = relationship("WorkflowExecution", back_populates="step_executions")
    step: Mapped["WorkflowStep"] = relationship("WorkflowStep", back_populates="executions")
    contact: Mapped[Optional["Contact"]] = relationship("Contact")
    approval: Mapped[Optional["StepApproval"]] = relationship(
        "StepApproval", back_populates="step_execution", uselist=False
    )

    def __repr__(self) -> str:
        return f"<WorkflowStepExecution(id={self.id}, step_id={self.step_id}, status='{self.status}')>"
