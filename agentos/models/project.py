"""
Project model - Represents open source projects that offer membership tiers.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company_membership import CompanyMembership
    from models.membership_tier import MembershipTier
    from models.project_tool_config import ProjectToolConfig


class Project(Base):
    """
    Project entity that offers membership tiers.
    
    Examples: PyTorch, TensorFlow, Kubernetes.
    Each project can have its own tool configurations (Slack workspace, HubSpot portal, etc.)
    and membership tiers with associated workflows.
    """

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tiers: Mapped[List["MembershipTier"]] = relationship(
        "MembershipTier", back_populates="project", cascade="all, delete-orphan"
    )
    tool_configs: Mapped[List["ProjectToolConfig"]] = relationship(
        "ProjectToolConfig", back_populates="project", cascade="all, delete-orphan"
    )
    memberships: Mapped[List["CompanyMembership"]] = relationship(
        "CompanyMembership", back_populates="project"
    )

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name='{self.name}')>"
