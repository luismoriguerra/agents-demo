"""
WorkflowDefinition model - Defines workflow templates for membership tiers.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.membership_tier import MembershipTier
    from models.workflow_execution import WorkflowExecution
    from models.workflow_step import WorkflowStep


class WorkflowDefinition(Base):
    """
    Workflow template that defines the steps to execute when a company
    joins a specific membership tier.
    
    Each tier can have one or more workflow definitions (e.g., onboarding, renewal).
    """

    __tablename__ = "workflow_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tier_id: Mapped[int] = mapped_column(Integer, ForeignKey("membership_tiers.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    tier: Mapped["MembershipTier"] = relationship("MembershipTier", back_populates="workflow_definitions")
    steps: Mapped[List["WorkflowStep"]] = relationship(
        "WorkflowStep", 
        back_populates="workflow", 
        cascade="all, delete-orphan",
        order_by="WorkflowStep.order"
    )
    executions: Mapped[List["WorkflowExecution"]] = relationship(
        "WorkflowExecution", back_populates="workflow"
    )

    def __repr__(self) -> str:
        return f"<WorkflowDefinition(id={self.id}, name='{self.name}', tier_id={self.tier_id})>"
