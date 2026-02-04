"""
WorkflowRecoveryTools - Tools for workflow recovery, retry, and approval operations.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class WorkflowRecoveryTools(Toolkit):
    """
    Tools for workflow recovery operations including resume, retry, skip, and approval.
    
    Used by the WorkflowOrchestrationAgent to handle failed or paused workflows.
    """

    def __init__(self, db_session=None):
        super().__init__(name="workflow_recovery_tools")
        self.db = db_session
        self.register(self.resume_workflow)
        self.register(self.retry_step)
        self.register(self.skip_step)
        self.register(self.approve_step)
        self.register(self.reject_step)
        self.register(self.bulk_retry_failed)
        self.register(self.get_pending_approvals)
        self.register(self.cancel_workflow)

    @tool(description="Resume a paused or failed workflow")
    def resume_workflow(
        self,
        execution_id: int,
        resume_mode: str = "continue"
    ) -> Dict[str, Any]:
        """
        Resume a paused or failed workflow.
        
        Args:
            execution_id: The workflow execution's ID
            resume_mode: How to resume:
                - "continue": Continue from current step
                - "retry_failed": Retry only failed steps
                - "skip_failed": Skip failed steps, continue with remaining
                - "restart": Restart entire workflow from beginning
                
        Returns:
            Updated execution status
        """
        from models import (
            WorkflowExecution, WorkflowStepExecution,
            WorkflowExecutionStatus, StepExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        if execution.status not in [
            WorkflowExecutionStatus.PAUSED_FAILURE.value,
            WorkflowExecutionStatus.PAUSED_APPROVAL.value,
            WorkflowExecutionStatus.PARTIALLY_COMPLETE.value
        ]:
            return {"error": f"Cannot resume workflow in status: {execution.status}"}
        
        if resume_mode == "continue":
            # Just mark as running to continue from current step
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
            
        elif resume_mode == "retry_failed":
            # Reset failed steps to pending
            execution.retry_failed_only = True
            for se in execution.step_executions:
                if se.status == StepExecutionStatus.FAILED.value:
                    se.status = StepExecutionStatus.PENDING.value
                    se.retry_attempt += 1
                    se.error_message = None
                    se.error_code = None
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
            execution.failed_steps = 0
            
        elif resume_mode == "skip_failed":
            # Mark failed steps as skipped
            for se in execution.step_executions:
                if se.status == StepExecutionStatus.FAILED.value:
                    se.status = StepExecutionStatus.SKIPPED.value
                    se.completed_at = datetime.utcnow()
                    execution.skipped_steps += 1
                    execution.failed_steps -= 1
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
            
        elif resume_mode == "restart":
            # Reset all steps to pending
            for se in execution.step_executions:
                se.status = StepExecutionStatus.PENDING.value
                se.started_at = None
                se.completed_at = None
                se.actual_result = None
                se.error_message = None
                se.error_code = None
                se.retry_attempt = 0
            execution.status = WorkflowExecutionStatus.PENDING.value
            execution.started_at = None
            execution.completed_at = None
            execution.paused_at = None
            execution.resumed_at = None
            execution.completed_steps = 0
            execution.failed_steps = 0
            execution.skipped_steps = 0
            execution.current_step_index = 0
        else:
            return {"error": f"Invalid resume_mode: {resume_mode}"}
        
        self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "resume_mode": resume_mode,
            "message": f"Workflow resumed with mode: {resume_mode}"
        }

    @tool(description="Manually retry a specific step")
    def retry_step(
        self,
        step_execution_id: int,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Manually retry a specific step.
        
        Args:
            step_execution_id: The step execution's ID
            force: If True, ignores max_retries limit
            
        Returns:
            Updated step execution status
        """
        from models import WorkflowStepExecution, StepExecutionStatus
        
        if not self.db:
            return {"error": "Database session not available"}
        
        step_exec = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.id == step_execution_id
        ).first()
        
        if not step_exec:
            return {"error": f"Step execution {step_execution_id} not found"}
        
        if step_exec.status != StepExecutionStatus.FAILED.value:
            return {"error": f"Can only retry failed steps (current: {step_exec.status})"}
        
        if not force and step_exec.retry_attempt >= step_exec.max_retries:
            return {
                "error": f"Max retries ({step_exec.max_retries}) exceeded. Use force=True to override."
            }
        
        # Reset step for retry
        step_exec.status = StepExecutionStatus.RETRYING.value
        step_exec.retry_attempt += 1
        step_exec.started_at = None
        step_exec.completed_at = None
        step_exec.actual_result = None
        
        # Add to error history
        if step_exec.error_history is None:
            step_exec.error_history = []
        step_exec.error_history.append({
            "attempt": step_exec.retry_attempt - 1,
            "error": step_exec.error_message,
            "error_code": step_exec.error_code,
            "timestamp": datetime.utcnow().isoformat()
        })
        step_exec.error_message = None
        step_exec.error_code = None
        
        self.db.commit()
        
        return {
            "step_execution_id": step_exec.id,
            "status": step_exec.status,
            "retry_attempt": step_exec.retry_attempt,
            "message": f"Step queued for retry (attempt {step_exec.retry_attempt})"
        }

    @tool(description="Manually skip a step and continue workflow")
    def skip_step(
        self,
        step_execution_id: int,
        reason: str
    ) -> Dict[str, Any]:
        """
        Manually skip a step and continue workflow.
        
        Args:
            step_execution_id: The step execution's ID
            reason: Reason for skipping (for audit)
            
        Returns:
            Updated step execution status
        """
        from models import (
            WorkflowStepExecution, WorkflowExecution,
            StepExecutionStatus, WorkflowExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        step_exec = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.id == step_execution_id
        ).first()
        
        if not step_exec:
            return {"error": f"Step execution {step_execution_id} not found"}
        
        # Record skip
        step_exec.status = StepExecutionStatus.SKIPPED.value
        step_exec.completed_at = datetime.utcnow()
        step_exec.actual_result = {
            "status": "skipped",
            "reason": reason,
            "skipped_at": datetime.utcnow().isoformat()
        }
        
        # Update execution counters
        execution = step_exec.execution
        if step_exec.status == StepExecutionStatus.FAILED.value:
            execution.failed_steps -= 1
        execution.skipped_steps += 1
        
        # Check if workflow can continue
        if execution.status == WorkflowExecutionStatus.PAUSED_FAILURE.value:
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
        
        self.db.commit()
        
        return {
            "step_execution_id": step_exec.id,
            "status": step_exec.status,
            "reason": reason,
            "message": f"Step skipped: {reason}"
        }

    @tool(description="Approve a pending step approval")
    def approve_step(
        self,
        approval_id: int,
        approved_by: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Approve a pending step approval.
        
        Args:
            approval_id: The approval request's ID
            approved_by: User ID who is approving
            reason: Optional reason for approval
            
        Returns:
            Updated approval and step execution status
        """
        from models import (
            StepApproval, WorkflowStepExecution, WorkflowExecution,
            ApprovalStatus, StepExecutionStatus, WorkflowExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        approval = self.db.query(StepApproval).filter(
            StepApproval.id == approval_id
        ).first()
        
        if not approval:
            return {"error": f"Approval {approval_id} not found"}
        
        if approval.status != ApprovalStatus.PENDING.value:
            return {"error": f"Approval is not pending (current: {approval.status})"}
        
        # Check if expired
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
        
        # Update workflow execution to continue
        execution = step_exec.execution
        if execution.status == WorkflowExecutionStatus.PAUSED_APPROVAL.value:
            execution.status = WorkflowExecutionStatus.RUNNING.value
            execution.resumed_at = datetime.utcnow()
        
        self.db.commit()
        
        return {
            "approval_id": approval.id,
            "status": approval.status,
            "step_execution_id": step_exec.id,
            "step_status": step_exec.status,
            "message": "Step approved and ready to execute"
        }

    @tool(description="Reject a pending step approval")
    def reject_step(
        self,
        approval_id: int,
        rejected_by: str,
        reason: str
    ) -> Dict[str, Any]:
        """
        Reject a pending step approval.
        
        Args:
            approval_id: The approval request's ID
            rejected_by: User ID who is rejecting
            reason: Reason for rejection (required)
            
        Returns:
            Updated approval and step execution status
        """
        from models import (
            StepApproval, WorkflowStepExecution,
            ApprovalStatus, StepExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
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
        
        # Update execution counters
        execution = step_exec.execution
        execution.skipped_steps += 1
        
        self.db.commit()
        
        return {
            "approval_id": approval.id,
            "status": approval.status,
            "step_execution_id": step_exec.id,
            "step_status": step_exec.status,
            "message": f"Step rejected: {reason}"
        }

    @tool(description="Retry all failed steps in a workflow")
    def bulk_retry_failed(self, execution_id: int) -> Dict[str, Any]:
        """
        Retry all failed steps in a workflow.
        
        Args:
            execution_id: The workflow execution's ID
            
        Returns:
            Summary of steps queued for retry
        """
        from models import (
            WorkflowExecution, WorkflowStepExecution,
            StepExecutionStatus, WorkflowExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        # Find all failed steps
        failed_steps = [
            se for se in execution.step_executions
            if se.status == StepExecutionStatus.FAILED.value
        ]
        
        if not failed_steps:
            return {"message": "No failed steps to retry"}
        
        # Reset all failed steps
        retry_count = 0
        for step_exec in failed_steps:
            step_exec.status = StepExecutionStatus.RETRYING.value
            step_exec.retry_attempt += 1
            step_exec.started_at = None
            step_exec.completed_at = None
            step_exec.actual_result = None
            
            # Add to error history
            if step_exec.error_history is None:
                step_exec.error_history = []
            step_exec.error_history.append({
                "attempt": step_exec.retry_attempt - 1,
                "error": step_exec.error_message,
                "error_code": step_exec.error_code,
                "timestamp": datetime.utcnow().isoformat()
            })
            step_exec.error_message = None
            step_exec.error_code = None
            retry_count += 1
        
        # Update execution
        execution.status = WorkflowExecutionStatus.RUNNING.value
        execution.failed_steps = 0
        execution.resumed_at = datetime.utcnow()
        
        self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "steps_queued_for_retry": retry_count,
            "message": f"Queued {retry_count} failed steps for retry"
        }

    @tool(description="Get all pending approvals")
    def get_pending_approvals(
        self,
        project_id: Optional[int] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Get all pending approval requests.
        
        Args:
            project_id: Optional filter by project ID
            limit: Maximum number of approvals to return
            
        Returns:
            List of pending approval requests with context
        """
        from models import StepApproval, ApprovalStatus
        
        if not self.db:
            return []
        
        query = self.db.query(StepApproval).filter(
            StepApproval.status == ApprovalStatus.PENDING.value
        )
        
        if project_id:
            query = query.join(
                StepApproval.step_execution
            ).join(
                "execution"
            ).join(
                "membership"
            ).filter(
                CompanyMembership.project_id == project_id
            )
        
        approvals = query.order_by(StepApproval.requested_at).limit(limit).all()
        
        return [
            {
                "approval_id": a.id,
                "step_execution_id": a.step_execution_id,
                "step_name": a.step_execution.step.name,
                "step_type": a.step_execution.step.step_type,
                "company": a.step_execution.execution.membership.company.name,
                "project": a.step_execution.execution.membership.project.name,
                "requested_at": a.requested_at.isoformat() if a.requested_at else None,
                "expires_at": a.expires_at.isoformat() if a.expires_at else None,
                "approval_context": a.approval_context,
                "is_expired": a.expires_at and a.expires_at < datetime.utcnow()
            }
            for a in approvals
        ]

    @tool(description="Cancel a workflow execution")
    def cancel_workflow(
        self,
        execution_id: int,
        reason: str,
        cancelled_by: str
    ) -> Dict[str, Any]:
        """
        Cancel a workflow execution.
        
        Args:
            execution_id: The workflow execution's ID
            reason: Reason for cancellation
            cancelled_by: User ID who is cancelling
            
        Returns:
            Updated execution status
        """
        from models import (
            WorkflowExecution, WorkflowStepExecution,
            WorkflowExecutionStatus, StepExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        if execution.status in [
            WorkflowExecutionStatus.COMPLETED.value,
            WorkflowExecutionStatus.CANCELLED.value,
            WorkflowExecutionStatus.FAILED.value
        ]:
            return {"error": f"Cannot cancel workflow in status: {execution.status}"}
        
        # Cancel all pending/running steps
        for se in execution.step_executions:
            if se.status in [
                StepExecutionStatus.PENDING.value,
                StepExecutionStatus.RUNNING.value,
                StepExecutionStatus.AWAITING_APPROVAL.value,
                StepExecutionStatus.RETRYING.value
            ]:
                se.status = StepExecutionStatus.CANCELLED.value
                se.completed_at = datetime.utcnow()
                se.actual_result = {
                    "status": "cancelled",
                    "reason": reason,
                    "cancelled_by": cancelled_by
                }
        
        execution.status = WorkflowExecutionStatus.CANCELLED.value
        execution.completed_at = datetime.utcnow()
        execution.error_message = f"Cancelled by {cancelled_by}: {reason}"
        
        self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "reason": reason,
            "message": "Workflow cancelled"
        }
