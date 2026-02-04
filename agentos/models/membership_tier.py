"""
MembershipTier model - Defines membership tiers for projects.
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company_membership import CompanyMembership
    from models.project import Project
    from models.workflow_definition import WorkflowDefinition


class MembershipTier(Base):
    """
    Membership tier definition for a project.
    
    Each tier (e.g., Gold, Platinum) has different features and pricing,
    and triggers a specific onboarding workflow.
    """

    __tablename__ = "membership_tiers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "Gold", "Platinum"
    level: Mapped[int] = mapped_column(Integer, nullable=False)  # Numeric priority (1=basic, 3=premium)
    price_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    features: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # Example features: {"slack": true, "whatsapp": true, "hubspot_sequences": true}
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="tiers")
    workflow_definitions: Mapped[List["WorkflowDefinition"]] = relationship(
        "WorkflowDefinition", back_populates="tier", cascade="all, delete-orphan"
    )
    memberships: Mapped[List["CompanyMembership"]] = relationship(
        "CompanyMembership", back_populates="tier"
    )

    def __repr__(self) -> str:
        return f"<MembershipTier(id={self.id}, name='{self.name}', level={self.level})>"
