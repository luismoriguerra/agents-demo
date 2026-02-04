"""
ApprovalService - Service for handling step approval requests.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


class ApprovalService:
    """
    Service class for managing step approval workflows.
    
    Handles:
    - Creating approval requests
    - Processing approvals and rejections
    - Expiring stale approvals
    - Notifying approvers
    """

    def __init__(self, db_session, notification_service=None):
        """
        Initialize the approval service.
        
        Args:
            db_session: SQLAlchemy database session
            notification_service: Optional notification service for sending alerts
        """
        self.db = db_session
        self.notification_service = notification_service

    def create_approval_request(
        self,
        step_execution_id: int,
        requested_by: str,
        timeout_hours: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create a new approval request for a step execution.
        
        Args:
            step_execution_id: The step execution's ID
            requested_by: User ID or "system" who requested the approval
            timeout_hours: Optional hours until approval expires
            
        Returns:
            Created approval request data
        """
        from models import (
            StepApproval, WorkflowStepExecution,
            ApprovalStatus, StepExecutionStatus
        )
        
        step_exec = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.id == step_execution_id
        ).first()
        
        if not step_exec:
            return {"error": f"Step execution {step_execution_id} not found"}
        
        # Check if approval already exists
        if step_exec.approval:
            return {
                "approval_id": step_exec.approval.id,
                "status": step_exec.approval.status,
                "message": "Approval request already exists"
            }
        
        step = step_exec.step
        contact = step_exec.contact
        
        # Build approval context
        approval_context = {
            "step_name": step.name,
            "step_type": step.step_type,
            "workflow_name": step_exec.execution.workflow.name,
            "company": step_exec.execution.membership.company.name,
            "project": step_exec.execution.membership.project.name,
            "tier": step_exec.execution.membership.tier.name,
            "target_contact": {
                "name": contact.name,
                "email": contact.email,
                "role": contact.role
            } if contact else None,
            "action_summary": self._build_action_summary(step, contact),
            "requires_reason": step.approval_type == "always",
            "preview_result": step_exec.preview_result
        }
        
        # Calculate expiration
        expires_at = None
        if timeout_hours:
            expires_at = datetime.utcnow() + timedelta(hours=timeout_hours)
        elif step.approval_timeout_hours:
            expires_at = datetime.utcnow() + timedelta(hours=step.approval_timeout_hours)
        
        # Create approval
        approval = StepApproval(
            step_execution_id=step_execution_id,
            requested_by=requested_by,
            requested_at=datetime.utcnow(),
            expires_at=expires_at,
            approval_context=approval_context,
            status=ApprovalStatus.PENDING.value
        )
        
        self.db.add(approval)
        
        # Update step execution status
        step_exec.status = StepExecutionStatus.AWAITING_APPROVAL.value
        
        self.db.commit()
        self.db.refresh(approval)
        
        # Send notification if service available
        if self.notification_service:
            self.notification_service.send_approval_request(
                approval_id=approval.id,
                approval_roles=step.approval_roles
            )
            approval.notification_sent = True
            self.db.commit()
        
        return {
            "approval_id": approval.id,
            "step_execution_id": step_execution_id,
            "status": approval.status,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "approval_context": approval_context,
            "message": "Approval request created"
        }

    def _build_action_summary(self, step, contact) -> str:
        """Build a human-readable action summary."""
        contact_info = contact.email if contact else "multiple contacts"
        
        summaries = {
            "slack_invite": f"Invite {contact_info} to Slack channel #{step.config.get('channel_name', 'unknown')}",
            "whatsapp_add": f"Add {contact.phone if contact else 'contact'} to WhatsApp group {step.config.get('group_name', 'unknown')}",
            "hubspot_email": f"Send '{step.config.get('template_name', 'email')}' template to {contact_info}",
            "hubspot_sequence": f"Enroll {contact_info} in '{step.config.get('sequence_name', 'sequence')}'"
        }
        
        return summaries.get(step.step_type, f"Execute {step.step_type} for {contact_info}")

    def approve(
        self,
        approval_id: int,
        approved_by: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Approve a pending approval request.
        
        Args:
            approval_id: The approval request's ID
            approved_by: User ID who is approving
            reason: Optional reason for approval
            
        Returns:
            Updated approval status
        """
        from models import (
            StepApproval, ApprovalStatus,
            StepExecutionStatus, WorkflowExecutionStatus
        )
        
        approval = self.db.query(StepApproval).filter(
            StepApproval.id == approval_id
        ).first()
        
        if not approval:
            return {"error": f"Approval {approval_id} not found"}
        
        if approval.status != ApprovalStatus.PENDING.value:
            return {"error": f"Approval is not pending (current: {approval.status})"}
        
        # Check expiration
        if approval.expires_at and approval.expires_at < datetime.utcnow():
            approval.status = ApprovalStatus.EXPIRED.value
            self.db.commit()
            return {"error": "Approval request has expired"}
        
        # Approve
        approval.status = ApprovalStatus.APPROVED.value
        approval.decided_at = datetime.utcnow()
        approval.decided_by = approved_by
        approval.decision_reason = reason
        
        # Update step execution
        step_exec = approval.step_execution
        step_exec.status = StepExecutionStatus.APPROVED.value
        
        # Update workflow execution if it was paused
        execution = step_exec.execution
        if execution.status == WorkflowExecutionStatus.PAUSED_APPROVAL.value:
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
        
        self.db.commit()
        
        return {
            "approval_id": approval.id,
            "status": "approved",
            "approved_by": approved_by,
            "step_execution_id": step_exec.id,
            "message": "Step approved successfully"
        }

    def reject(
        self,
        approval_id: int,
        rejected_by: str,
        reason: str
    ) -> Dict[str, Any]:
        """
        Reject a pending approval request.
        
        Args:
            approval_id: The approval request's ID
            rejected_by: User ID who is rejecting
            reason: Reason for rejection (required)
            
        Returns:
            Updated approval status
        """
        from models import StepApproval, ApprovalStatus, StepExecutionStatus
        
        approval = self.db.query(StepApproval).filter(
            StepApproval.id == approval_id
        ).first()
        
        if not approval:
            return {"error": f"Approval {approval_id} not found"}
        
        if approval.status != ApprovalStatus.PENDING.value:
            return {"error": f"Approval is not pending (current: {approval.status})"}
        
        # Reject
        approval.status = ApprovalStatus.REJECTED.value
        approval.decided_at = datetime.utcnow()
        approval.decided_by = rejected_by
        approval.decision_reason = reason
        
        # Update step execution
        step_exec = approval.step_execution
        step_exec.status = StepExecutionStatus.REJECTED.value
        step_exec.completed_at = datetime.utcnow()
        step_exec.actual_result = {
            "status": "rejected",
            "reason": reason,
            "rejected_by": rejected_by
        }
        
        # Update workflow counters
        execution = step_exec.execution
        execution.skipped_steps += 1
        
        self.db.commit()
        
        return {
            "approval_id": approval.id,
            "status": "rejected",
            "rejected_by": rejected_by,
            "reason": reason,
            "step_execution_id": step_exec.id,
            "message": "Step rejected"
        }

    def get_pending_approvals(
        self,
        project_id: Optional[int] = None,
        approver_role: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get all pending approval requests.
        
        Args:
            project_id: Optional filter by project ID
            approver_role: Optional filter by approver role
            limit: Maximum number of approvals to return
            
        Returns:
            List of pending approval requests
        """
        from models import StepApproval, ApprovalStatus
        
        query = self.db.query(StepApproval).filter(
            StepApproval.status == ApprovalStatus.PENDING.value
        )
        
        # Note: Filtering by project_id and approver_role would require joins
        # For now, filter in Python
        
        approvals = query.order_by(StepApproval.requested_at).limit(limit * 2).all()
        
        results = []
        for approval in approvals:
            step_exec = approval.step_execution
            execution = step_exec.execution
            membership = execution.membership
            step = step_exec.step
            
            # Filter by project if specified
            if project_id and membership.project_id != project_id:
                continue
            
            # Filter by role if specified
            if approver_role and step.approval_roles:
                if approver_role not in step.approval_roles:
                    continue
            
            results.append({
                "approval_id": approval.id,
                "step_execution_id": step_exec.id,
                "step_name": step.name,
                "step_type": step.step_type,
                "company": membership.company.name,
                "project": membership.project.name,
                "tier": membership.tier.name,
                "requested_at": approval.requested_at.isoformat() if approval.requested_at else None,
                "expires_at": approval.expires_at.isoformat() if approval.expires_at else None,
                "is_expired": approval.expires_at and approval.expires_at < datetime.utcnow(),
                "approval_context": approval.approval_context,
                "approval_roles": step.approval_roles
            })
            
            if len(results) >= limit:
                break
        
        return results

    def expire_stale_approvals(self) -> Dict[str, Any]:
        """
        Expire all stale approval requests that have passed their expiration time.
        
        Returns:
            Summary of expired approvals
        """
        from models import StepApproval, ApprovalStatus, StepExecutionStatus
        
        now = datetime.utcnow()
        
        stale_approvals = self.db.query(StepApproval).filter(
            StepApproval.status == ApprovalStatus.PENDING.value,
            StepApproval.expires_at < now
        ).all()
        
        expired_count = 0
        for approval in stale_approvals:
            approval.status = ApprovalStatus.EXPIRED.value
            approval.decided_at = now
            
            # Update step execution
            step_exec = approval.step_execution
            step_exec.status = StepExecutionStatus.SKIPPED.value
            step_exec.completed_at = now
            step_exec.actual_result = {
                "status": "expired",
                "message": "Approval request expired"
            }
            
            # Update workflow counters
            execution = step_exec.execution
            execution.skipped_steps += 1
            
            expired_count += 1
        
        self.db.commit()
        
        return {
            "expired_count": expired_count,
            "message": f"Expired {expired_count} stale approval requests"
        }
