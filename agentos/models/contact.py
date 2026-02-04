"""
Contact model - Represents contacts within a company.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.company import Company


class Contact(Base):
    """
    Contact within a company that will be added to channels, groups, and email lists.
    
    Each contact has a role (primary, technical, billing) that determines
    which workflow steps they're included in.
    """

    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(Integer, ForeignKey("companies.id"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # For WhatsApp
    role: Mapped[str] = mapped_column(String(100), nullable=False)  # "primary", "technical", "billing"
    
    # External system IDs (populated after integration)
    slack_user_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    hubspot_contact_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="contacts")

    def __repr__(self) -> str:
        return f"<Contact(id={self.id}, name='{self.name}', email='{self.email}', role='{self.role}')>"
