# Database Schema Design

This document describes the database schema for the Membership Workflow System.

## Overview

The system uses PostgreSQL with the pgvector extension for vector embeddings. All models use SQLAlchemy 2.0+ ORM.

## Entity Relationship Diagram

```
┌─────────────┐       ┌─────────────────────┐       ┌───────────────────┐
│   Project   │───────│  ProjectToolConfig  │       │  MembershipTier   │
└─────────────┘       └─────────────────────┘       └───────────────────┘
       │                                                     │
       │                                                     │
       ▼                                                     ▼
┌─────────────────────┐                          ┌─────────────────────┐
│  CompanyMembership  │◄─────────────────────────│ WorkflowDefinition  │
└─────────────────────┘                          └─────────────────────┘
       │                                                     │
       │                                                     │
       ▼                                                     ▼
┌─────────────────────┐                          ┌─────────────────────┐
│ WorkflowExecution   │◄─────────────────────────│   WorkflowStep      │
└─────────────────────┘                          └─────────────────────┘
       │                                                     │
       │                                                     │
       ▼                                                     ▼
┌─────────────────────┐                          ┌─────────────────────┐
│WorkflowStepExecution│◄─────────────────────────│    StepApproval     │
└─────────────────────┘                          └─────────────────────┘
       │
       │
       ▼
┌─────────────┐       ┌─────────────┐
│   Contact   │───────│   Company   │
└─────────────┘       └─────────────┘
```

## Core Tables

### projects

Stores project information (e.g., PyTorch, TensorFlow).

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| name | VARCHAR(255) | Project name |
| description | TEXT | Project description |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Relationships:**
- Has many `membership_tiers`
- Has many `project_tool_configs`
- Has many `company_memberships`

### companies

Companies that can register for memberships.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| name | VARCHAR(255) | Company name |
| domain | VARCHAR(255) | Company domain (e.g., intel.com) |
| logo_url | VARCHAR(500) | Company logo URL |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Indexes:**
- `ix_companies_name` on `name`
- `ix_companies_domain` on `domain`

### contacts

Individual contacts within a company.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| company_id | INTEGER | FK to companies |
| name | VARCHAR(255) | Contact's full name |
| email | VARCHAR(255) | Email address |
| phone | VARCHAR(50) | Phone number for WhatsApp |
| role | VARCHAR(50) | Role: primary, technical, billing |
| slack_user_id | VARCHAR(50) | Slack user ID once found |
| hubspot_contact_id | VARCHAR(50) | HubSpot contact ID |
| created_at | TIMESTAMP | Creation timestamp |

**Indexes:**
- `ix_contacts_email` on `email`
- `ix_contacts_company_id` on `company_id`

### membership_tiers

Available membership tiers for each project.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| project_id | INTEGER | FK to projects |
| name | VARCHAR(100) | Tier name (Gold, Platinum) |
| level | INTEGER | Tier level for ordering |
| price_annual | DECIMAL(10,2) | Annual price |
| features | JSON | Feature flags |
| created_at | TIMESTAMP | Creation timestamp |

**Example features JSON:**
```json
{
    "slack_private_channel": true,
    "whatsapp_group": true,
    "hubspot_welcome_sequence": true,
    "priority_support": true,
    "early_access": false
}
```

### project_tool_configs

Per-project configuration for integration tools.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| project_id | INTEGER | FK to projects |
| tool_type | VARCHAR(50) | Tool type: slack, whatsapp, hubspot, email, discord |
| is_enabled | BOOLEAN | Whether tool is enabled |
| config | JSON | Tool-specific configuration |
| last_validated_at | TIMESTAMP | Last validation time |
| validation_status | VARCHAR(20) | Status: valid, invalid, unknown |
| validation_error | TEXT | Error message if invalid |
| created_at | TIMESTAMP | Creation timestamp |
| updated_at | TIMESTAMP | Last update timestamp |

**Unique Constraint:** `(project_id, tool_type)`

**Example config for Slack:**
```json
{
    "workspace_id": "T0123PYTORCH",
    "workspace_domain": "pytorch.slack.com",
    "bot_token_secret": "PYTORCH_SLACK_BOT_TOKEN",
    "default_channel_id": "C0123456789"
}
```

### company_memberships

Links companies to projects with a specific tier.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| company_id | INTEGER | FK to companies |
| project_id | INTEGER | FK to projects |
| tier_id | INTEGER | FK to membership_tiers |
| status | VARCHAR(20) | Status: pending, active, expired, cancelled |
| start_date | DATE | Membership start |
| end_date | DATE | Membership end |
| created_at | TIMESTAMP | Creation timestamp |

**Indexes:**
- `ix_company_memberships_status` on `status`
- `ix_company_memberships_company_id` on `company_id`

## Workflow Tables

### workflow_definitions

Templates for workflows executed when companies join a tier.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| tier_id | INTEGER | FK to membership_tiers |
| name | VARCHAR(255) | Workflow name |
| description | TEXT | Workflow description |
| is_active | BOOLEAN | Whether workflow is active |
| created_at | TIMESTAMP | Creation timestamp |

### workflow_steps

Individual steps within a workflow.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| workflow_id | INTEGER | FK to workflow_definitions |
| name | VARCHAR(255) | Step name |
| step_type | VARCHAR(50) | Type: slack_invite, whatsapp_add, hubspot_email, hubspot_sequence |
| order | INTEGER | Execution order |
| config | JSON | Step-specific configuration |
| is_required | BOOLEAN | Whether step is required |
| max_retries | INTEGER | Maximum retry attempts |
| retry_delay_seconds | INTEGER | Delay between retries |
| requires_approval | BOOLEAN | Whether step needs approval |
| approval_type | VARCHAR(20) | Type: none, always, on_warning, on_first_contact |
| approval_roles | JSON | List of roles that can approve |
| approval_timeout_hours | INTEGER | Hours before approval expires |
| on_failure | VARCHAR(20) | Failure policy: pause, retry, skip, abort |
| created_at | TIMESTAMP | Creation timestamp |

**Example config for slack_invite:**
```json
{
    "channel_id": "C0123456789",
    "channel_name": "pytorch-gold-members",
    "contact_roles": ["primary", "technical"]
}
```

### workflow_executions

Tracks execution of workflows for specific memberships.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| membership_id | INTEGER | FK to company_memberships |
| workflow_id | INTEGER | FK to workflow_definitions |
| status | VARCHAR(30) | Status (see below) |
| preview_data | JSON | Preview data before execution |
| started_at | TIMESTAMP | Execution start time |
| completed_at | TIMESTAMP | Execution end time |
| paused_at | TIMESTAMP | When execution was paused |
| resumed_at | TIMESTAMP | When execution was resumed |
| error_message | TEXT | Error message if failed |
| triggered_by | VARCHAR(100) | Who triggered the execution |
| current_step_index | INTEGER | Current step being executed |
| total_steps | INTEGER | Total steps in workflow |
| completed_steps | INTEGER | Number of completed steps |
| failed_steps | INTEGER | Number of failed steps |
| skipped_steps | INTEGER | Number of skipped steps |
| resume_from_step_id | INTEGER | Step to resume from |
| retry_failed_only | BOOLEAN | Whether to only retry failed |
| created_at | TIMESTAMP | Creation timestamp |

**Status Values:**
- `pending` - Not started
- `running` - Currently executing
- `completed` - Successfully finished
- `failed` - Failed with error
- `paused_approval` - Waiting for human approval
- `paused_failure` - Paused due to step failure
- `cancelled` - Manually cancelled

### workflow_step_executions

Tracks execution of individual steps.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| execution_id | INTEGER | FK to workflow_executions |
| step_id | INTEGER | FK to workflow_steps |
| contact_id | INTEGER | FK to contacts (optional) |
| status | VARCHAR(30) | Status (see below) |
| is_preview | BOOLEAN | Whether this is a preview |
| preview_result | JSON | Preview result data |
| actual_result | JSON | Actual execution result |
| started_at | TIMESTAMP | Step start time |
| completed_at | TIMESTAMP | Step end time |
| retry_attempt | INTEGER | Current retry attempt |
| max_retries | INTEGER | Maximum retries allowed |
| next_retry_at | TIMESTAMP | When to retry next |
| error_message | TEXT | Error message |
| error_code | VARCHAR(50) | Error code |
| error_history | JSON | History of errors |

**Status Values:**
- `pending` - Not started
- `running` - Currently executing
- `completed` - Successfully finished
- `failed` - Failed with error
- `skipped` - Skipped by user
- `awaiting_approval` - Waiting for approval
- `approved` - Approved, ready to execute
- `rejected` - Rejected by approver
- `retrying` - Being retried

### step_approvals

Tracks human approval requests.

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| step_execution_id | INTEGER | FK to workflow_step_executions |
| requested_at | TIMESTAMP | When approval was requested |
| requested_by | VARCHAR(100) | Who requested |
| expires_at | TIMESTAMP | When approval expires |
| approval_context | JSON | Context for approver |
| status | VARCHAR(20) | Status: pending, approved, rejected, expired |
| decided_at | TIMESTAMP | When decision was made |
| decided_by | VARCHAR(100) | Who decided |
| decision_reason | TEXT | Reason for decision |
| notification_sent | BOOLEAN | Whether notification was sent |
| notification_channels | JSON | Channels notified |
| reminder_count | INTEGER | Number of reminders sent |
| last_reminder_at | TIMESTAMP | Last reminder time |

## Migrations

Migrations are managed with Alembic. See [how-to-use-alembic.md](how-to-use-alembic.md) for details.

### Creating New Migrations

```bash
# Auto-generate from model changes
make db-new

# Create empty migration for custom SQL
make db-new-empty
```

### Applying Migrations

```bash
# Apply all pending
make db-migrate

# Rollback last
make db-rollback

# View history
make db-history
```

## Indexes

Key indexes for query performance:

| Table | Index | Columns |
|-------|-------|---------|
| companies | ix_companies_name | name |
| companies | ix_companies_domain | domain |
| contacts | ix_contacts_email | email |
| contacts | ix_contacts_company_id | company_id |
| company_memberships | ix_company_memberships_status | status |
| workflow_executions | ix_workflow_executions_status | status |
| workflow_step_executions | ix_workflow_step_executions_status | status |

## Best Practices

1. **Use JSON columns sparingly** - Only for truly dynamic data (features, config)
2. **Add indexes for FK columns** - Foreign keys used in JOINs should be indexed
3. **Use appropriate cascade deletes** - Workflow steps cascade delete when workflow is deleted
4. **Timestamp all records** - Always include `created_at`, update `updated_at` on changes
5. **Use enums for status fields** - Define status values in Python enums for type safety
