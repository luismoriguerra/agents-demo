"""
WorkflowExecution model - Tracks workflow execution instances.
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company_membership import CompanyMembership
    from models.workflow_definition import WorkflowDefinition
    from models.workflow_step_execution import WorkflowStepExecution


class WorkflowExecutionStatus(str, Enum):
    """Workflow execution status values."""
    PREVIEW = "preview"              # Preview generated, not yet confirmed
    PENDING = "pending"              # Confirmed, waiting to start
    RUNNING = "running"              # Currently executing steps
    PAUSED_APPROVAL = "paused_approval"  # Waiting for human approval on a step
    PAUSED_FAILURE = "paused_failure"    # Paused due to step failure
    PARTIALLY_COMPLETE = "partially_complete"  # Some steps done, others pending/failed
    COMPLETED = "completed"          # All steps successfully completed
    FAILED = "failed"                # Workflow failed (unrecoverable)
    CANCELLED = "cancelled"          # Manually cancelled


class WorkflowExecution(Base):
    """
    Execution instance of a workflow for a specific membership.
    
    Tracks the overall status, progress, and stores preview data.
    Supports pause/resume and selective re-execution of failed steps.
    """

    __tablename__ = "workflow_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    membership_id: Mapped[int] = mapped_column(Integer, ForeignKey("company_memberships.id"), nullable=False)
    workflow_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_definitions.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default=WorkflowExecutionStatus.PREVIEW.value)
    
    # Preview data (stores the full preview results)
    preview_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    paused_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    triggered_by: Mapped[str] = mapped_column(String(255), nullable=False)  # User ID or "system"
    
    # Progress tracking
    current_step_index: Mapped[int] = mapped_column(Integer, default=0)
    total_steps: Mapped[int] = mapped_column(Integer, default=0)
    completed_steps: Mapped[int] = mapped_column(Integer, default=0)
    failed_steps: Mapped[int] = mapped_column(Integer, default=0)
    skipped_steps: Mapped[int] = mapped_column(Integer, default=0)
    
    # Resume control
    resume_from_step_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    retry_failed_only: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    membership: Mapped["CompanyMembership"] = relationship("CompanyMembership", back_populates="workflow_executions")
    workflow: Mapped["WorkflowDefinition"] = relationship("WorkflowDefinition", back_populates="executions")
    step_executions: Mapped[List["WorkflowStepExecution"]] = relationship(
        "WorkflowStepExecution", back_populates="execution", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<WorkflowExecution(id={self.id}, workflow_id={self.workflow_id}, status='{self.status}')>"
