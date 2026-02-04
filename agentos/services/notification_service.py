"""
NotificationService - Service for sending notifications about approval requests.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional


class NotificationService:
    """
    Service class for sending notifications.
    
    Handles:
    - Sending approval request notifications
    - Sending approval decision notifications
    - Sending workflow status updates
    - Managing notification channels (email, Slack, etc.)
    """

    def __init__(self, db_session, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the notification service.
        
        Args:
            db_session: SQLAlchemy database session
            config: Optional configuration for notification channels
        """
        self.db = db_session
        self.config = config or {}
        self.enabled_channels = self.config.get("enabled_channels", ["email", "slack"])

    def send_approval_request(
        self,
        approval_id: int,
        approval_roles: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send notifications for an approval request.
        
        Args:
            approval_id: The approval request's ID
            approval_roles: List of roles that can approve
            
        Returns:
            Notification result
        """
        from models import StepApproval
        
        approval = self.db.query(StepApproval).filter(
            StepApproval.id == approval_id
        ).first()
        
        if not approval:
            return {"error": f"Approval {approval_id} not found"}
        
        step_exec = approval.step_execution
        execution = step_exec.execution
        membership = execution.membership
        step = step_exec.step
        
        # Build notification message
        message = {
            "subject": f"Approval Required: {step.name}",
            "body": self._build_approval_message(approval),
            "approval_id": approval_id,
            "approval_url": f"/approvals/{approval_id}",
            "company": membership.company.name,
            "project": membership.project.name,
            "step_type": step.step_type,
            "expires_at": approval.expires_at.isoformat() if approval.expires_at else None
        }
        
        # Send via enabled channels
        channels_sent = []
        
        if "email" in self.enabled_channels:
            result = self._send_email_notification(message, approval_roles)
            if result.get("success"):
                channels_sent.append("email")
        
        if "slack" in self.enabled_channels:
            result = self._send_slack_notification(message, approval_roles)
            if result.get("success"):
                channels_sent.append("slack")
        
        # Update approval record
        approval.notification_sent = True
        approval.notification_channels = channels_sent
        self.db.commit()
        
        return {
            "approval_id": approval_id,
            "channels_sent": channels_sent,
            "message": f"Notification sent via {', '.join(channels_sent)}"
        }

    def _build_approval_message(self, approval) -> str:
        """Build the approval notification message."""
        context = approval.approval_context
        step_exec = approval.step_execution
        
        lines = [
            f"A workflow step requires your approval:",
            f"",
            f"Step: {context.get('step_name')}",
            f"Type: {context.get('step_type')}",
            f"Workflow: {context.get('workflow_name')}",
            f"Company: {context.get('company')}",
            f"Project: {context.get('project')}",
            f"Tier: {context.get('tier')}",
        ]
        
        if context.get("target_contact"):
            contact = context["target_contact"]
            lines.append(f"Target: {contact['name']} ({contact['email']})")
        
        if context.get("action_summary"):
            lines.append(f"")
            lines.append(f"Action: {context['action_summary']}")
        
        if approval.expires_at:
            lines.append(f"")
            lines.append(f"Expires: {approval.expires_at.isoformat()}")
        
        return "\n".join(lines)

    def _send_email_notification(
        self,
        message: Dict[str, Any],
        approval_roles: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send email notification.
        
        In a real implementation, this would use an email service.
        """
        # Mock implementation - would integrate with email service
        print(f"[EMAIL] Sending approval request notification:")
        print(f"  Subject: {message['subject']}")
        print(f"  To roles: {approval_roles or ['admin']}")
        
        return {
            "success": True,
            "channel": "email",
            "recipients": approval_roles or ["admin"]
        }

    def _send_slack_notification(
        self,
        message: Dict[str, Any],
        approval_roles: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send Slack notification.
        
        In a real implementation, this would use the Slack API.
        """
        # Mock implementation - would integrate with Slack
        print(f"[SLACK] Sending approval request notification:")
        print(f"  Message: {message['subject']}")
        print(f"  Channel: #approvals")
        
        return {
            "success": True,
            "channel": "slack",
            "slack_channel": "#approvals"
        }

    def send_workflow_status_update(
        self,
        execution_id: int,
        status: str,
        message: str
    ) -> Dict[str, Any]:
        """
        Send a workflow status update notification.
        
        Args:
            execution_id: The workflow execution's ID
            status: Current status
            message: Status message
            
        Returns:
            Notification result
        """
        from models import WorkflowExecution
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        membership = execution.membership
        
        notification = {
            "subject": f"Workflow {status}: {execution.workflow.name}",
            "body": message,
            "execution_id": execution_id,
            "company": membership.company.name,
            "project": membership.project.name,
            "status": status
        }
        
        # Send via enabled channels
        channels_sent = []
        
        if "slack" in self.enabled_channels:
            print(f"[SLACK] Workflow status update: {status} - {message}")
            channels_sent.append("slack")
        
        return {
            "execution_id": execution_id,
            "channels_sent": channels_sent,
            "message": f"Status update sent via {', '.join(channels_sent)}"
        }

    def send_reminder(
        self,
        approval_id: int
    ) -> Dict[str, Any]:
        """
        Send a reminder for a pending approval.
        
        Args:
            approval_id: The approval request's ID
            
        Returns:
            Reminder result
        """
        from models import StepApproval, ApprovalStatus
        
        approval = self.db.query(StepApproval).filter(
            StepApproval.id == approval_id
        ).first()
        
        if not approval:
            return {"error": f"Approval {approval_id} not found"}
        
        if approval.status != ApprovalStatus.PENDING.value:
            return {"error": f"Approval is not pending (current: {approval.status})"}
        
        # Build reminder message
        message = {
            "subject": f"Reminder: Approval Required - {approval.approval_context.get('step_name')}",
            "body": f"This is a reminder that an approval is pending.\n\n{self._build_approval_message(approval)}",
            "approval_id": approval_id
        }
        
        # Send reminder
        channels_sent = []
        
        if "email" in self.enabled_channels:
            print(f"[EMAIL] Sending reminder for approval {approval_id}")
            channels_sent.append("email")
        
        if "slack" in self.enabled_channels:
            print(f"[SLACK] Sending reminder for approval {approval_id}")
            channels_sent.append("slack")
        
        # Update reminder tracking
        approval.reminder_count += 1
        approval.last_reminder_at = datetime.utcnow()
        self.db.commit()
        
        return {
            "approval_id": approval_id,
            "reminder_count": approval.reminder_count,
            "channels_sent": channels_sent,
            "message": f"Reminder #{approval.reminder_count} sent"
        }
