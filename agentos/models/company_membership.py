"""
CompanyMembership model - Records company memberships to projects.
"""

from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company import Company
    from models.membership_tier import MembershipTier
    from models.project import Project
    from models.workflow_execution import WorkflowExecution


class CompanyMembership(Base):
    """
    Record of a company's membership to a project tier.
    
    Tracks the membership lifecycle and triggers workflow executions.
    """

    __tablename__ = "company_memberships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False)
    tier_id: Mapped[int] = mapped_column(Integer, ForeignKey("membership_tiers.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    # Status values: "pending", "active", "expired", "cancelled"
    
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="memberships")
    project: Mapped["Project"] = relationship("Project", back_populates="memberships")
    tier: Mapped["MembershipTier"] = relationship("MembershipTier", back_populates="memberships")
    workflow_executions: Mapped[List["WorkflowExecution"]] = relationship(
        "WorkflowExecution", back_populates="membership", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<CompanyMembership(id={self.id}, company_id={self.company_id}, project_id={self.project_id}, status='{self.status}')>"
