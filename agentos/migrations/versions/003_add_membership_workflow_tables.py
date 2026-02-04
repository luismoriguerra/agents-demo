"""Add membership workflow tables

Creates tables for the membership workflow system:
- companies: Companies that register for memberships
- contacts: Company contacts
- membership_tiers: Tier definitions for projects
- project_tool_configs: Per-project tool configurations
- company_memberships: Membership records
- workflow_definitions: Workflow templates
- workflow_steps: Steps within workflows
- workflow_executions: Workflow execution instances
- workflow_step_executions: Step execution tracking
- step_approvals: Human approval tracking

Revision ID: 003
Revises: 002
Create Date: 2026-02-03

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all membership workflow tables."""
    
    # 1. Companies table
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=False),
        sa.Column("logo_url", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_companies_name", "companies", ["name"])
    op.create_index("ix_companies_domain", "companies", ["domain"])
    
    # 2. Contacts table
    op.create_table(
        "contacts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("role", sa.String(length=100), nullable=False),
        sa.Column("slack_user_id", sa.String(length=50), nullable=True),
        sa.Column("hubspot_contact_id", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_contacts_email", "contacts", ["email"])
    op.create_index("ix_contacts_company_id", "contacts", ["company_id"])
    
    # 3. Membership tiers table
    op.create_table(
        "membership_tiers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("price_annual", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("features", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_membership_tiers_project_id", "membership_tiers", ["project_id"])
    
    # 4. Project tool configs table
    op.create_table(
        "project_tool_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("tool_type", sa.String(length=50), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=True, default=True),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("last_validated_at", sa.DateTime(), nullable=True),
        sa.Column("validation_status", sa.String(length=50), nullable=True),
        sa.Column("validation_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "tool_type", name="uq_project_tool"),
    )
    op.create_index("ix_project_tool_configs_project_id", "project_tool_configs", ["project_id"])
    
    # 5. Company memberships table
    op.create_table(
        "company_memberships",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("tier_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tier_id"], ["membership_tiers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_company_memberships_company_id", "company_memberships", ["company_id"])
    op.create_index("ix_company_memberships_project_id", "company_memberships", ["project_id"])
    op.create_index("ix_company_memberships_status", "company_memberships", ["status"])
    
    # 6. Workflow definitions table
    op.create_table(
        "workflow_definitions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tier_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["tier_id"], ["membership_tiers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workflow_definitions_tier_id", "workflow_definitions", ["tier_id"])
    
    # 7. Workflow steps table
    op.create_table(
        "workflow_steps",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("step_type", sa.String(length=50), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=True, default=True),
        sa.Column("max_retries", sa.Integer(), nullable=True, default=3),
        sa.Column("retry_delay_seconds", sa.Integer(), nullable=True, default=60),
        sa.Column("requires_approval", sa.Boolean(), nullable=True, default=False),
        sa.Column("approval_type", sa.String(length=50), nullable=True, default="none"),
        sa.Column("approval_roles", sa.JSON(), nullable=True),
        sa.Column("approval_timeout_hours", sa.Integer(), nullable=True),
        sa.Column("on_failure", sa.String(length=50), nullable=True, default="pause"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflow_definitions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workflow_steps_workflow_id", "workflow_steps", ["workflow_id"])
    op.create_index("ix_workflow_steps_order", "workflow_steps", ["workflow_id", "order"])
    
    # 8. Workflow executions table
    op.create_table(
        "workflow_executions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("membership_id", sa.Integer(), nullable=False),
        sa.Column("workflow_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("preview_data", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("paused_at", sa.DateTime(), nullable=True),
        sa.Column("resumed_at", sa.DateTime(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("triggered_by", sa.String(length=255), nullable=False),
        sa.Column("current_step_index", sa.Integer(), nullable=True, default=0),
        sa.Column("total_steps", sa.Integer(), nullable=True, default=0),
        sa.Column("completed_steps", sa.Integer(), nullable=True, default=0),
        sa.Column("failed_steps", sa.Integer(), nullable=True, default=0),
        sa.Column("skipped_steps", sa.Integer(), nullable=True, default=0),
        sa.Column("resume_from_step_id", sa.Integer(), nullable=True),
        sa.Column("retry_failed_only", sa.Boolean(), nullable=True, default=False),
        sa.ForeignKeyConstraint(["membership_id"], ["company_memberships.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflow_definitions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workflow_executions_membership_id", "workflow_executions", ["membership_id"])
    op.create_index("ix_workflow_executions_status", "workflow_executions", ["status"])
    
    # 9. Workflow step executions table
    op.create_table(
        "workflow_step_executions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("execution_id", sa.Integer(), nullable=False),
        sa.Column("step_id", sa.Integer(), nullable=False),
        sa.Column("contact_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("is_preview", sa.Boolean(), nullable=True, default=False),
        sa.Column("preview_result", sa.JSON(), nullable=True),
        sa.Column("actual_result", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("retry_attempt", sa.Integer(), nullable=True, default=0),
        sa.Column("max_retries", sa.Integer(), nullable=True, default=3),
        sa.Column("next_retry_at", sa.DateTime(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_history", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["execution_id"], ["workflow_executions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["step_id"], ["workflow_steps.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workflow_step_executions_execution_id", "workflow_step_executions", ["execution_id"])
    op.create_index("ix_workflow_step_executions_status", "workflow_step_executions", ["status"])
    
    # 10. Step approvals table
    op.create_table(
        "step_approvals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("step_execution_id", sa.Integer(), nullable=False),
        sa.Column("requested_at", sa.DateTime(), nullable=True),
        sa.Column("requested_by", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("approval_context", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=True, default="pending"),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
        sa.Column("decided_by", sa.String(length=255), nullable=True),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("notification_sent", sa.Boolean(), nullable=True, default=False),
        sa.Column("notification_channels", sa.JSON(), nullable=True),
        sa.Column("reminder_count", sa.Integer(), nullable=True, default=0),
        sa.Column("last_reminder_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["step_execution_id"], ["workflow_step_executions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_step_approvals_step_execution_id", "step_approvals", ["step_execution_id"])
    op.create_index("ix_step_approvals_status", "step_approvals", ["status"])


def downgrade() -> None:
    """Drop all membership workflow tables in reverse order."""
    op.drop_table("step_approvals")
    op.drop_table("workflow_step_executions")
    op.drop_table("workflow_executions")
    op.drop_table("workflow_steps")
    op.drop_table("workflow_definitions")
    op.drop_table("company_memberships")
    op.drop_table("project_tool_configs")
    op.drop_table("membership_tiers")
    op.drop_table("contacts")
    op.drop_table("companies")
