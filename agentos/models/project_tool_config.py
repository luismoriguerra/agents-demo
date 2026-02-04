"""
ProjectToolConfig model - Stores project-specific tool configurations.
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.project import Project


class ToolType(str, Enum):
    """Supported integration tool types."""
    SLACK = "slack"
    WHATSAPP = "whatsapp"
    HUBSPOT = "hubspot"
    EMAIL = "email"  # For generic SMTP
    DISCORD = "discord"  # Future expansion


class ProjectToolConfig(Base):
    """
    Project-specific tool configuration.
    
    Each project (e.g., PyTorch, TensorFlow) can have its own Slack workspace,
    HubSpot portal, WhatsApp Business account, etc.
    
    Example configs per tool_type:
    
    SLACK:
    {
        "workspace_id": "T0123PYTORCH",
        "workspace_name": "PyTorch Foundation",
        "workspace_domain": "pytorch.slack.com",
        "bot_token_secret": "PYTORCH_SLACK_BOT_TOKEN",
        "default_channel_id": "C0123456789",
        "admin_user_ids": ["U001", "U002"]
    }
    
    WHATSAPP:
    {
        "business_account_id": "1234567890",
        "phone_number_id": "0987654321",
        "access_token_secret": "PYTORCH_WHATSAPP_TOKEN",
        "default_group_id": "123456789@g.us",
        "webhook_verify_token": "..."
    }
    
    HUBSPOT:
    {
        "portal_id": "12345678",
        "portal_name": "PyTorch Foundation",
        "access_token_secret": "PYTORCH_HUBSPOT_TOKEN",
        "default_owner_id": "123456",
        "welcome_email_template_id": "12345",
        "onboarding_sequence_id": "67890"
    }
    """

    __tablename__ = "project_tool_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False)
    tool_type: Mapped[str] = mapped_column(String(50), nullable=False)  # "slack", "whatsapp", "hubspot"
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Connection/Auth Configuration (encrypted references in production)
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    
    # Validation & Health
    last_validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    validation_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # "valid", "invalid", "expired"
    validation_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="tool_configs")

    # Unique constraint: one config per tool per project
    __table_args__ = (
        UniqueConstraint('project_id', 'tool_type', name='uq_project_tool'),
    )

    def __repr__(self) -> str:
        return f"<ProjectToolConfig(id={self.id}, project_id={self.project_id}, tool_type='{self.tool_type}')>"
