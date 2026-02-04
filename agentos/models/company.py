"""
Company model - Represents companies that register for project memberships.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company_membership import CompanyMembership
    from models.contact import Contact


class Company(Base):
    """
    Company entity that can register for project membership tiers.
    
    Example: Intel, Google, Meta registering for PyTorch membership.
    """

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g., "Intel"
    domain: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g., "intel.com"
    logo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    contacts: Mapped[List["Contact"]] = relationship(
        "Contact", back_populates="company", cascade="all, delete-orphan"
    )
    memberships: Mapped[List["CompanyMembership"]] = relationship(
        "CompanyMembership", back_populates="company", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Company(id={self.id}, name='{self.name}', domain='{self.domain}')>"
