"""
WorkflowTools - Tools for workflow orchestration and preview generation.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class WorkflowTools(Toolkit):
    """
    Tools for workflow orchestration, preview generation, and execution.
    
    Used by the WorkflowOrchestrationAgent to manage workflow lifecycles.
    """

    def __init__(self, db_session=None):
        super().__init__(name="workflow_tools")
        self.db = db_session
        self.register(self.get_workflow_for_tier)
        self.register(self.generate_workflow_preview)
        self.register(self.confirm_workflow_execution)
        self.register(self.execute_workflow)
        self.register(self.get_execution_status)
        self.register(self.update_step_execution_status)

    @tool(description="Get workflow definition for a membership tier")
    def get_workflow_for_tier(self, tier_id: int) -> Dict[str, Any]:
        """
        Get the active workflow definition for a membership tier.
        
        Args:
            tier_id: The membership tier's ID
            
        Returns:
            Workflow definition with steps
        """
        from models import WorkflowDefinition
        
        if self.db:
            workflow = self.db.query(WorkflowDefinition).filter(
                WorkflowDefinition.tier_id == tier_id,
                WorkflowDefinition.is_active == True
            ).first()
            
            if workflow:
                return {
                    "id": workflow.id,
                    "name": workflow.name,
                    "description": workflow.description,
                    "tier_id": workflow.tier_id,
                    "steps": [
                        {
                            "id": s.id,
                            "name": s.name,
                            "step_type": s.step_type,
                            "order": s.order,
                            "config": s.config,
                            "is_required": s.is_required,
                            "requires_approval": s.requires_approval,
                            "approval_type": s.approval_type,
                            "approval_roles": s.approval_roles,
                            "on_failure": s.on_failure,
                            "max_retries": s.max_retries
                        }
                        for s in sorted(workflow.steps, key=lambda x: x.order)
                    ]
                }
            
            return {"error": f"No active workflow found for tier {tier_id}"}
        
        return {"error": "Database session not available"}

    @tool(description="Generate a preview of workflow execution")
    def generate_workflow_preview(
        self,
        membership_id: int,
        triggered_by: str = "system"
    ) -> Dict[str, Any]:
        """
        Generate a preview of all workflow steps without executing them.
        
        This validates each step and returns what would happen during execution.
        Creates a WorkflowExecution record in 'preview' status.
        
        Args:
            membership_id: The membership's ID
            triggered_by: User ID or "system" who triggered the preview
            
        Returns:
            Preview data with all steps and their validation status
        """
        from models import (
            CompanyMembership, WorkflowDefinition, WorkflowExecution,
            WorkflowStepExecution, WorkflowExecutionStatus
        )
        
        if not self.db:
            return {"error": "Database session not available"}
        
        # Get membership with related data
        membership = self.db.query(CompanyMembership).filter(
            CompanyMembership.id == membership_id
        ).first()
        
        if not membership:
            return {"error": f"Membership {membership_id} not found"}
        
        # Get workflow for tier
        workflow = self.db.query(WorkflowDefinition).filter(
            WorkflowDefinition.tier_id == membership.tier_id,
            WorkflowDefinition.is_active == True
        ).first()
        
        if not workflow:
            return {"error": f"No active workflow for tier {membership.tier_id}"}
        
        # Create workflow execution in preview status
        execution = WorkflowExecution(
            membership_id=membership_id,
            workflow_id=workflow.id,
            status=WorkflowExecutionStatus.PREVIEW.value,
            triggered_by=triggered_by,
            total_steps=len(workflow.steps),
            created_at=datetime.utcnow()
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        
        # Get contacts for the company
        contacts = [
            {
                "id": c.id,
                "name": c.name,
                "email": c.email,
                "phone": c.phone,
                "role": c.role
            }
            for c in membership.company.contacts
        ]
        
        # Generate preview for each step
        steps_preview = []
        steps_requiring_approval = 0
        ready_count = 0
        warning_count = 0
        error_count = 0
        
        for step in sorted(workflow.steps, key=lambda x: x.order):
            # Determine which contacts this step applies to
            contact_roles = step.config.get("contact_roles", ["primary"])
            applicable_contacts = [c for c in contacts if c["role"] in contact_roles]
            
            # Create step execution records for each applicable contact
            for contact in applicable_contacts:
                step_execution = WorkflowStepExecution(
                    execution_id=execution.id,
                    step_id=step.id,
                    contact_id=contact["id"],
                    status="preview",
                    is_preview=True,
                    preview_result={
                        "action": step.step_type,
                        "target": contact["email"],
                        "would_execute": True
                    }
                )
                self.db.add(step_execution)
            
            # Generate preview data
            validation_status = "ready"  # Default - real validation would check integrations
            validation_message = "Ready to execute"
            
            # Simulate some validation scenarios
            if step.step_type == "whatsapp_add":
                has_phone = any(c.get("phone") for c in applicable_contacts)
                if not has_phone:
                    validation_status = "warning"
                    validation_message = "Some contacts missing phone numbers"
                    warning_count += 1
                else:
                    ready_count += 1
            else:
                ready_count += 1
            
            # Check if approval is required
            requires_approval = step.requires_approval
            if step.approval_type == "on_warning" and validation_status == "warning":
                requires_approval = True
            
            if requires_approval:
                steps_requiring_approval += 1
            
            step_preview = {
                "order": step.order,
                "step_id": step.id,
                "type": step.step_type,
                "name": step.name,
                "action": f"Execute {step.step_type}",
                "targets": [c["email"] for c in applicable_contacts],
                "details": step.config,
                "validation": {
                    "status": validation_status,
                    "message": validation_message
                },
                "approval": {
                    "required": requires_approval,
                    "type": step.approval_type,
                    "approvers": step.approval_roles,
                    "timeout_hours": step.approval_timeout_hours
                } if requires_approval else {"required": False},
                "failure_handling": {
                    "on_failure": step.on_failure,
                    "max_retries": step.max_retries
                },
                "is_required": step.is_required
            }
            steps_preview.append(step_preview)
        
        self.db.commit()
        
        # Build preview data
        preview_data = {
            "execution_id": execution.id,
            "membership": {
                "id": membership.id,
                "company": membership.company.name,
                "project": membership.project.name,
                "tier": membership.tier.name,
                "contacts": contacts
            },
            "workflow_preview": {
                "workflow_id": workflow.id,
                "workflow_name": workflow.name,
                "total_steps": len(workflow.steps),
                "steps_requiring_approval": steps_requiring_approval,
                "steps": steps_preview,
                "summary": {
                    "ready": ready_count,
                    "warnings": warning_count,
                    "errors": error_count,
                    "requires_approval": steps_requiring_approval,
                    "can_execute": error_count == 0,
                    "will_pause_for_approval": steps_requiring_approval > 0
                }
            },
            "generated_at": datetime.utcnow().isoformat()
        }
        
        # Store preview data in execution
        execution.preview_data = preview_data
        self.db.commit()
        
        return preview_data

    @tool(description="Confirm and start workflow execution")
    def confirm_workflow_execution(
        self,
        execution_id: int,
        confirmed: bool = True
    ) -> Dict[str, Any]:
        """
        Confirm a previewed workflow and start execution.
        
        Args:
            execution_id: The workflow execution's ID
            confirmed: Whether to confirm (True) or cancel (False)
            
        Returns:
            Updated execution status
        """
        from models import WorkflowExecution, WorkflowExecutionStatus
        
        if not self.db:
            return {"error": "Database session not available"}
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        if execution.status != WorkflowExecutionStatus.PREVIEW.value:
            return {"error": f"Execution is not in preview status (current: {execution.status})"}
        
        if confirmed:
            execution.status = WorkflowExecutionStatus.PENDING.value
            message = "Workflow confirmed and ready to execute"
        else:
            execution.status = WorkflowExecutionStatus.CANCELLED.value
            message = "Workflow cancelled"
        
        self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "message": message
        }

    @tool(description="Execute a confirmed workflow")
    def execute_workflow(self, execution_id: int) -> Dict[str, Any]:
        """
        Execute a confirmed workflow.
        
        This method starts the workflow execution and processes steps.
        Steps requiring approval will pause the workflow.
        
        Args:
            execution_id: The workflow execution's ID
            
        Returns:
            Execution status and progress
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
            WorkflowExecutionStatus.PENDING.value,
            WorkflowExecutionStatus.PAUSED_APPROVAL.value,
            WorkflowExecutionStatus.PAUSED_FAILURE.value
        ]:
            return {"error": f"Cannot execute workflow in status: {execution.status}"}
        
        # Update status to running
        execution.status = WorkflowExecutionStatus.RUNNING.value
        execution.started_at = execution.started_at or datetime.utcnow()
        execution.resumed_at = datetime.utcnow() if execution.paused_at else None
        self.db.commit()
        
        # Get pending step executions
        step_executions = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.execution_id == execution_id,
            WorkflowStepExecution.status.in_([
                StepExecutionStatus.PENDING.value,
                StepExecutionStatus.PREVIEW.value,
                StepExecutionStatus.APPROVED.value
            ])
        ).all()
        
        # Process each step
        for step_exec in step_executions:
            step = step_exec.step
            
            # Check if step requires approval and doesn't have it
            if step.requires_approval and step_exec.status not in [
                StepExecutionStatus.APPROVED.value
            ]:
                step_exec.status = StepExecutionStatus.AWAITING_APPROVAL.value
                execution.status = WorkflowExecutionStatus.PAUSED_APPROVAL.value
                execution.paused_at = datetime.utcnow()
                self.db.commit()
                
                return {
                    "execution_id": execution.id,
                    "status": execution.status,
                    "message": f"Paused for approval: {step.name}",
                    "pending_approval_step": {
                        "step_id": step.id,
                        "step_execution_id": step_exec.id,
                        "name": step.name,
                        "type": step.step_type
                    }
                }
            
            # Execute the step (placeholder - real execution would call integration agents)
            step_exec.status = StepExecutionStatus.RUNNING.value
            step_exec.started_at = datetime.utcnow()
            self.db.commit()
            
            # Simulate step execution (in real implementation, this would call integration agents)
            step_exec.status = StepExecutionStatus.SUCCESS.value
            step_exec.completed_at = datetime.utcnow()
            step_exec.actual_result = {
                "status": "success",
                "message": f"Successfully executed {step.step_type}"
            }
            execution.completed_steps += 1
            self.db.commit()
        
        # Check if all steps are complete
        all_complete = all(
            se.status in [
                StepExecutionStatus.SUCCESS.value,
                StepExecutionStatus.SKIPPED.value
            ]
            for se in execution.step_executions
        )
        
        if all_complete:
            execution.status = WorkflowExecutionStatus.COMPLETED.value
            execution.completed_at = datetime.utcnow()
            self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "progress": {
                "total": execution.total_steps,
                "completed": execution.completed_steps,
                "failed": execution.failed_steps,
                "skipped": execution.skipped_steps
            }
        }

    @tool(description="Get detailed status of a workflow execution")
    def get_execution_status(self, execution_id: int) -> Dict[str, Any]:
        """
        Get detailed status of a workflow execution including all steps.
        
        Args:
            execution_id: The workflow execution's ID
            
        Returns:
            Detailed execution status with all step statuses
        """
        from models import WorkflowExecution
        
        if not self.db:
            return {"error": "Database session not available"}
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        # Group step executions by status
        step_statuses = {}
        pending_approvals = []
        failed_steps = []
        
        for se in execution.step_executions:
            status = se.status
            step_statuses[status] = step_statuses.get(status, 0) + 1
            
            if se.status == "awaiting_approval" and se.approval:
                pending_approvals.append({
                    "step_execution_id": se.id,
                    "step_name": se.step.name,
                    "approval_id": se.approval.id,
                    "requested_at": se.approval.requested_at.isoformat() if se.approval.requested_at else None
                })
            
            if se.status == "failed":
                failed_steps.append({
                    "step_execution_id": se.id,
                    "step_name": se.step.name,
                    "error_code": se.error_code,
                    "error_message": se.error_message,
                    "retry_attempt": se.retry_attempt,
                    "max_retries": se.max_retries
                })
        
        # Determine resume options
        resume_options = []
        if execution.status in ["paused_failure", "partially_complete"]:
            resume_options = ["continue", "retry_failed", "skip_failed"]
        elif execution.status == "paused_approval":
            resume_options = ["wait_for_approval"]
        
        return {
            "execution_id": execution.id,
            "status": execution.status,
            "workflow_name": execution.workflow.name,
            "membership": {
                "company": execution.membership.company.name,
                "project": execution.membership.project.name,
                "tier": execution.membership.tier.name
            },
            "progress": {
                "total": execution.total_steps,
                "completed": execution.completed_steps,
                "failed": execution.failed_steps,
                "skipped": execution.skipped_steps
            },
            "step_statuses": step_statuses,
            "pending_approvals": pending_approvals,
            "failed_steps": failed_steps,
            "can_resume": execution.status in ["paused_failure", "paused_approval", "partially_complete"],
            "resume_options": resume_options,
            "timestamps": {
                "created_at": execution.created_at.isoformat() if execution.created_at else None,
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "paused_at": execution.paused_at.isoformat() if execution.paused_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None
            }
        }

    @tool(description="Update step execution status")
    def update_step_execution_status(
        self,
        step_execution_id: int,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        error_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update the status of a step execution.
        
        Args:
            step_execution_id: The step execution's ID
            status: New status value
            result: Optional result data
            error_message: Optional error message if failed
            error_code: Optional error code if failed
            
        Returns:
            Updated step execution data
        """
        from models import WorkflowStepExecution
        
        if not self.db:
            return {"error": "Database session not available"}
        
        step_exec = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.id == step_execution_id
        ).first()
        
        if not step_exec:
            return {"error": f"Step execution {step_execution_id} not found"}
        
        step_exec.status = status
        
        if result:
            step_exec.actual_result = result
        
        if status == "running":
            step_exec.started_at = datetime.utcnow()
        elif status in ["success", "failed", "skipped"]:
            step_exec.completed_at = datetime.utcnow()
        
        if error_message:
            step_exec.error_message = error_message
        if error_code:
            step_exec.error_code = error_code
        
        self.db.commit()
        
        return {
            "step_execution_id": step_exec.id,
            "status": step_exec.status,
            "updated": True
        }
