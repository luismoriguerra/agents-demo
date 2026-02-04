# Workflow Orchestration

This document describes the workflow orchestration system for membership onboarding.

## Overview

When a company registers for a membership tier, an onboarding workflow is executed. The workflow consists of multiple steps that integrate with external services (Slack, WhatsApp, HubSpot).

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Membership Workflow Team                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐  │
│  │  Registration   │───▶│   Orchestrator  │───▶│   Integrations  │  │
│  │     Agent       │    │     Agent       │    │     Agents      │  │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘  │
│                                │                        │            │
│                                ▼                        ▼            │
│                     ┌─────────────────┐      ┌─────────────────┐    │
│                     │ WorkflowExecutor│      │  Slack Agent    │    │
│                     │    Service      │      │  WhatsApp Agent │    │
│                     └─────────────────┘      │  HubSpot Agent  │    │
│                                              └─────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
```

## Workflow Lifecycle

### State Machine

```
                    ┌─────────┐
                    │ pending │
                    └────┬────┘
                         │ start
                         ▼
                    ┌─────────┐
              ┌─────│ running │─────┐
              │     └────┬────┘     │
              │          │          │
     approval │   error  │ complete │
     required │          │          │
              ▼          ▼          ▼
    ┌─────────────┐  ┌────────┐  ┌───────────┐
    │   paused_   │  │ failed │  │ completed │
    │  approval   │  └────────┘  └───────────┘
    └──────┬──────┘       ▲
           │              │
   approve │    reject    │
           │              │
           ▼              │
    ┌─────────────┐       │
    │   running   │───────┘
    └─────────────┘  retry failed
```

### Workflow Execution Flow

1. **Preview Generation**
   - User requests preview of workflow
   - System validates all contacts and configurations
   - Returns list of actions that WOULD be taken
   - No actual changes are made

2. **Confirmation**
   - User reviews preview
   - Confirms execution should proceed
   - System creates execution record

3. **Execution**
   - Steps execute in order
   - Each step can succeed, fail, or require approval
   - Progress is tracked in real-time

4. **Completion or Pause**
   - Workflow completes when all steps finish
   - Workflow pauses if step requires approval or fails

## Step Types

### slack_invite

Invites contacts to a Slack channel.

```json
{
    "step_type": "slack_invite",
    "config": {
        "channel_id": "C0123456789",
        "channel_name": "pytorch-gold-members",
        "contact_roles": ["primary", "technical"]
    }
}
```

**Actions:**
1. Validate user exists in Slack workspace
2. Check if user already in channel
3. Send invitation to channel

### whatsapp_add

Adds contacts to a WhatsApp group.

```json
{
    "step_type": "whatsapp_add",
    "config": {
        "group_id": "123456789@g.us",
        "group_name": "PyTorch Gold Partners",
        "contact_roles": ["primary"]
    }
}
```

**Actions:**
1. Validate phone number format
2. Check if phone has WhatsApp
3. Add to group

### hubspot_email

Sends an email through HubSpot.

```json
{
    "step_type": "hubspot_email",
    "config": {
        "template_id": "12345678",
        "template_name": "Gold Member Welcome",
        "contact_roles": ["primary", "technical", "billing"]
    }
}
```

**Actions:**
1. Validate contact exists in HubSpot
2. Check subscription status
3. Send templated email

### hubspot_sequence

Enrolls contacts in a HubSpot sequence.

```json
{
    "step_type": "hubspot_sequence",
    "config": {
        "sequence_id": "87654321",
        "sequence_name": "Gold Onboarding",
        "contact_roles": ["primary"]
    }
}
```

**Actions:**
1. Validate contact
2. Check if already enrolled
3. Enroll in sequence

## Failure Handling

### Failure Policies

Each step can have an `on_failure` policy:

| Policy | Description |
|--------|-------------|
| `retry` | Automatically retry up to `max_retries` times |
| `pause` | Pause workflow, wait for manual intervention |
| `skip` | Mark as skipped, continue to next step |
| `abort` | Stop workflow, mark as failed |

### Retry Logic

```python
max_retries = 3
retry_delay_seconds = 60

# Exponential backoff
delay = retry_delay_seconds * (2 ** retry_attempt)
```

### Recovery Options

When a workflow is paused:

1. **Resume** - Continue from current step
2. **Retry Failed** - Retry only failed steps
3. **Skip Failed** - Mark failed as skipped, continue
4. **Restart** - Start workflow from beginning
5. **Cancel** - Cancel the workflow

## Human Approval

### Approval Types

| Type | Description |
|------|-------------|
| `none` | No approval required |
| `always` | Always require approval |
| `on_warning` | Require if validation has warnings |
| `on_first_contact` | Require for first contact only |

### Approval Flow

```
Step needs approval
        │
        ▼
┌───────────────────┐
│ Create Approval   │
│    Request        │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│ Send Notification │───▶ Email, Slack
└────────┬──────────┘
         │
         ▼
┌───────────────────┐     ┌──────────────┐
│ Wait for Decision │────▶│   Timeout?   │
└────────┬──────────┘     └──────┬───────┘
         │                       │
    ┌────┴────┐            ┌─────▼─────┐
    ▼         ▼            │  Expired  │
┌───────┐ ┌────────┐       └───────────┘
│Approve│ │ Reject │
└───┬───┘ └────┬───┘
    │          │
    ▼          ▼
┌───────┐ ┌────────────┐
│Execute│ │Skip or Fail│
└───────┘ └────────────┘
```

### Approval Roles

Approvals can be restricted to specific roles:

```python
approval_roles = ["admin", "marketing_manager"]
```

## Preview Mode

Preview mode validates what WOULD happen without making changes.

### Preview Response

```json
{
    "membership_id": 1,
    "workflow": "Gold Member Onboarding",
    "total_steps": 4,
    "contacts_affected": 3,
    "preview_steps": [
        {
            "order": 1,
            "action": "Invite to #pytorch-gold-members Slack channel",
            "contacts": ["john.smith@intel.com", "jane.doe@intel.com"],
            "status": "ready"
        },
        {
            "order": 2,
            "action": "Add to PyTorch Gold Partners WhatsApp group",
            "contacts": ["John Smith (+1-555-123-4567)"],
            "status": "ready"
        },
        {
            "order": 3,
            "action": "Send Gold Member Welcome email",
            "contacts": ["john.smith@intel.com", "jane.doe@intel.com", "bob.johnson@intel.com"],
            "status": "requires_approval",
            "approval_note": "Email sending requires manual approval"
        },
        {
            "order": 4,
            "action": "Enroll in Gold Onboarding sequence",
            "contacts": ["john.smith@intel.com"],
            "status": "ready"
        }
    ]
}
```

## API Endpoints

### Generate Preview

```http
POST /api/workflows/{membership_id}/preview
```

### Execute Workflow

```http
POST /api/workflows/{execution_id}/execute
```

### Get Status

```http
GET /api/workflows/{execution_id}/status
```

### Resume Paused Workflow

```http
POST /api/workflows/{execution_id}/resume
Content-Type: application/json

{
    "mode": "continue",  // or "retry_failed", "skip_failed", "restart"
    "step_id": 123       // optional, to resume from specific step
}
```

### Retry Single Step

```http
POST /api/workflows/{execution_id}/steps/{step_execution_id}/retry
```

### Skip Single Step

```http
POST /api/workflows/{execution_id}/steps/{step_execution_id}/skip
```

### Approve Step

```http
POST /api/approvals/{approval_id}/approve
Content-Type: application/json

{
    "reason": "Looks good to proceed"
}
```

### Reject Step

```http
POST /api/approvals/{approval_id}/reject
Content-Type: application/json

{
    "reason": "Contact email is incorrect"
}
```

## Best Practices

### Workflow Design

1. **Order steps by dependency** - Put prerequisite steps first
2. **Make steps idempotent** - Safe to retry without side effects
3. **Use appropriate failure policies** - Critical steps should `pause`, optional should `skip`
4. **Require approval for emails** - Sending emails is hard to undo

### Monitoring

1. **Track execution metrics** - Time per step, failure rates
2. **Set up alerts** - Notify when workflows are stuck
3. **Review approval queue** - Don't let approvals expire

### Contact Roles

Use roles to target specific contacts for each step:

| Role | Typical Actions |
|------|-----------------|
| `primary` | All communications |
| `technical` | Slack, technical docs |
| `billing` | Invoice emails only |

## Example: Gold Tier Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                  Gold Member Onboarding Workflow                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Step 1: Invite to Slack Channel                                │
│  ├── Type: slack_invite                                         │
│  ├── Channel: #pytorch-gold-members                             │
│  ├── Contacts: primary, technical                               │
│  ├── Requires Approval: No                                      │
│  └── On Failure: retry (5 times)                                │
│                                                                  │
│  Step 2: Add to WhatsApp Group                                  │
│  ├── Type: whatsapp_add                                         │
│  ├── Group: PyTorch Gold Partners                               │
│  ├── Contacts: primary                                          │
│  ├── Requires Approval: No                                      │
│  └── On Failure: skip (optional)                                │
│                                                                  │
│  Step 3: Send Welcome Email                                     │
│  ├── Type: hubspot_email                                        │
│  ├── Template: Gold Member Welcome                              │
│  ├── Contacts: all                                              │
│  ├── Requires Approval: Yes (always)                            │
│  └── On Failure: pause                                          │
│                                                                  │
│  Step 4: Enroll in Onboarding Sequence                          │
│  ├── Type: hubspot_sequence                                     │
│  ├── Sequence: Gold Onboarding                                  │
│  ├── Contacts: primary                                          │
│  ├── Requires Approval: Yes (on_warning)                        │
│  └── On Failure: pause                                          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```
