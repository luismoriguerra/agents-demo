"""
WorkflowExecutor - Service for executing workflows with step-by-step processing.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from tools.tool_config_resolver import ToolConfigResolver
from tools.slack_toolkit import SlackToolkit
from tools.whatsapp_toolkit import WhatsAppToolkit
from tools.hubspot_toolkit import HubSpotToolkit


class WorkflowExecutor:
    """
    Service class for executing workflows.
    
    Handles the step-by-step execution of workflows, including:
    - Preview generation
    - Step execution with appropriate integration toolkits
    - Error handling and retry logic
    - Approval flow management
    """

    def __init__(self, db_session, tool_config_resolver: Optional[ToolConfigResolver] = None):
        """
        Initialize the workflow executor.
        
        Args:
            db_session: SQLAlchemy database session
            tool_config_resolver: Resolver for project-specific tool configs
        """
        self.db = db_session
        self.resolver = tool_config_resolver or ToolConfigResolver(db_session)
        
        # Initialize toolkits with resolver
        self.slack_toolkit = SlackToolkit(tool_config_resolver=self.resolver)
        self.whatsapp_toolkit = WhatsAppToolkit(tool_config_resolver=self.resolver)
        self.hubspot_toolkit = HubSpotToolkit(tool_config_resolver=self.resolver)

    def execute_step(
        self,
        step_execution_id: int,
        project_id: int,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Execute a single workflow step.
        
        Args:
            step_execution_id: The step execution's ID
            project_id: The project's ID for tool config resolution
            preview_only: If True, only validate without executing
            
        Returns:
            Execution result with status and details
        """
        from models import WorkflowStepExecution, StepExecutionStatus
        
        step_exec = self.db.query(WorkflowStepExecution).filter(
            WorkflowStepExecution.id == step_execution_id
        ).first()
        
        if not step_exec:
            return {"error": f"Step execution {step_execution_id} not found"}
        
        step = step_exec.step
        contact = step_exec.contact
        
        # Update status to running
        if not preview_only:
            step_exec.status = StepExecutionStatus.RUNNING.value
            step_exec.started_at = datetime.utcnow()
            self.db.commit()
        
        try:
            # Route to appropriate toolkit based on step type
            result = self._execute_step_by_type(
                step_type=step.step_type,
                config=step.config,
                contact=contact,
                project_id=project_id,
                preview_only=preview_only
            )
            
            if not preview_only:
                if result.get("success"):
                    step_exec.status = StepExecutionStatus.SUCCESS.value
                    step_exec.actual_result = result
                else:
                    step_exec.status = StepExecutionStatus.FAILED.value
                    step_exec.error_message = result.get("message")
                    step_exec.error_code = result.get("error_code")
                
                step_exec.completed_at = datetime.utcnow()
                self.db.commit()
            
            return result
            
        except Exception as e:
            if not preview_only:
                step_exec.status = StepExecutionStatus.FAILED.value
                step_exec.error_message = str(e)
                step_exec.error_code = "EXECUTION_ERROR"
                step_exec.completed_at = datetime.utcnow()
                self.db.commit()
            
            return {
                "success": False,
                "status": "error",
                "error_code": "EXECUTION_ERROR",
                "message": str(e)
            }

    def _execute_step_by_type(
        self,
        step_type: str,
        config: Dict[str, Any],
        contact: Any,
        project_id: int,
        preview_only: bool
    ) -> Dict[str, Any]:
        """
        Execute a step based on its type using the appropriate toolkit.
        
        Args:
            step_type: Type of step (slack_invite, whatsapp_add, etc.)
            config: Step configuration
            contact: Contact object
            project_id: Project ID
            preview_only: Whether to only preview
            
        Returns:
            Execution result
        """
        if step_type == "slack_invite":
            return self.slack_toolkit.invite_to_channel(
                project_id=project_id,
                email=contact.email if contact else config.get("email"),
                channel_id=config.get("channel_id"),
                channel_name=config.get("channel_name"),
                preview_only=preview_only
            )
        
        elif step_type == "whatsapp_add":
            return self.whatsapp_toolkit.add_to_group(
                project_id=project_id,
                phone=contact.phone if contact else config.get("phone"),
                group_id=config.get("group_id"),
                group_name=config.get("group_name"),
                preview_only=preview_only
            )
        
        elif step_type == "hubspot_email":
            return self.hubspot_toolkit.send_email(
                project_id=project_id,
                email=contact.email if contact else config.get("email"),
                template_id=config.get("template_id"),
                template_name=config.get("template_name"),
                preview_only=preview_only
            )
        
        elif step_type == "hubspot_sequence":
            return self.hubspot_toolkit.enroll_in_sequence(
                project_id=project_id,
                email=contact.email if contact else config.get("email"),
                sequence_id=config.get("sequence_id"),
                sequence_name=config.get("sequence_name"),
                preview_only=preview_only
            )
        
        else:
            return {
                "success": False,
                "status": "unknown_step_type",
                "message": f"Unknown step type: {step_type}"
            }

    def generate_full_preview(
        self,
        membership_id: int
    ) -> Dict[str, Any]:
        """
        Generate a full preview for a membership workflow.
        
        Args:
            membership_id: The membership's ID
            
        Returns:
            Complete preview data with all steps validated
        """
        from models import (
            CompanyMembership, WorkflowDefinition,
            WorkflowExecution, WorkflowStepExecution, WorkflowExecutionStatus
        )
        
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
        
        project_id = membership.project_id
        
        # Create execution record
        execution = WorkflowExecution(
            membership_id=membership_id,
            workflow_id=workflow.id,
            status=WorkflowExecutionStatus.PREVIEW.value,
            triggered_by="system",
            total_steps=len(workflow.steps),
            created_at=datetime.utcnow()
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        
        # Generate preview for each step and contact
        steps_preview = []
        contacts = list(membership.company.contacts)
        
        for step in sorted(workflow.steps, key=lambda x: x.order):
            contact_roles = step.config.get("contact_roles", ["primary"])
            applicable_contacts = [c for c in contacts if c.role in contact_roles]
            
            for contact in applicable_contacts:
                # Create step execution record
                step_exec = WorkflowStepExecution(
                    execution_id=execution.id,
                    step_id=step.id,
                    contact_id=contact.id,
                    status="preview",
                    is_preview=True
                )
                self.db.add(step_exec)
                self.db.commit()
                self.db.refresh(step_exec)
                
                # Execute preview
                preview_result = self.execute_step(
                    step_execution_id=step_exec.id,
                    project_id=project_id,
                    preview_only=True
                )
                
                step_exec.preview_result = preview_result
                self.db.commit()
                
                steps_preview.append({
                    "step_execution_id": step_exec.id,
                    "step_id": step.id,
                    "step_name": step.name,
                    "step_type": step.step_type,
                    "order": step.order,
                    "contact": {
                        "id": contact.id,
                        "name": contact.name,
                        "email": contact.email,
                        "role": contact.role
                    },
                    "preview": preview_result,
                    "requires_approval": step.requires_approval,
                    "approval_type": step.approval_type,
                    "on_failure": step.on_failure
                })
        
        # Build full preview
        preview_data = {
            "execution_id": execution.id,
            "membership": {
                "id": membership.id,
                "company": membership.company.name,
                "project": membership.project.name,
                "tier": membership.tier.name
            },
            "workflow": {
                "id": workflow.id,
                "name": workflow.name,
                "total_steps": len(workflow.steps)
            },
            "steps": steps_preview,
            "summary": {
                "total_step_executions": len(steps_preview),
                "requires_approval": sum(1 for s in steps_preview if s["requires_approval"]),
                "ready": sum(1 for s in steps_preview if s["preview"].get("status") == "preview"),
                "warnings": sum(1 for s in steps_preview if s["preview"].get("status") == "warning"),
                "errors": sum(1 for s in steps_preview if not s["preview"].get("success", True))
            },
            "generated_at": datetime.utcnow().isoformat()
        }
        
        # Store preview data
        execution.preview_data = preview_data
        self.db.commit()
        
        return preview_data

    def execute_workflow(
        self,
        execution_id: int
    ) -> Dict[str, Any]:
        """
        Execute all pending steps in a workflow.
        
        Args:
            execution_id: The workflow execution's ID
            
        Returns:
            Execution result with final status
        """
        from models import (
            WorkflowExecution, WorkflowStepExecution,
            WorkflowExecutionStatus, StepExecutionStatus, StepApproval
        )
        
        execution = self.db.query(WorkflowExecution).filter(
            WorkflowExecution.id == execution_id
        ).first()
        
        if not execution:
            return {"error": f"Execution {execution_id} not found"}
        
        project_id = execution.membership.project_id
        
        # Update status to running
        execution.status = WorkflowExecutionStatus.RUNNING.value
        execution.started_at = execution.started_at or datetime.utcnow()
        self.db.commit()
        
        # Get all step executions ordered by step order
        step_executions = sorted(
            execution.step_executions,
            key=lambda se: se.step.order
        )
        
        for step_exec in step_executions:
            # Skip already completed/skipped steps
            if step_exec.status in [
                StepExecutionStatus.SUCCESS.value,
                StepExecutionStatus.SKIPPED.value
            ]:
                continue
            
            step = step_exec.step
            
            # Check if approval is required
            if step.requires_approval and step_exec.status not in [
                StepExecutionStatus.APPROVED.value
            ]:
                # Create approval request if not exists
                if not step_exec.approval:
                    approval = StepApproval(
                        step_execution_id=step_exec.id,
                        requested_by="system",
                        requested_at=datetime.utcnow(),
                        approval_context={
                            "step_name": step.name,
                            "step_type": step.step_type,
                            "target": step_exec.contact.email if step_exec.contact else "N/A"
                        }
                    )
                    self.db.add(approval)
                
                step_exec.status = StepExecutionStatus.AWAITING_APPROVAL.value
                execution.status = WorkflowExecutionStatus.PAUSED_APPROVAL.value
                execution.paused_at = datetime.utcnow()
                self.db.commit()
                
                return {
                    "execution_id": execution.id,
                    "status": "paused_approval",
                    "message": f"Waiting for approval: {step.name}",
                    "step": {
                        "step_id": step.id,
                        "name": step.name,
                        "type": step.step_type
                    }
                }
            
            # Execute the step
            result = self.execute_step(
                step_execution_id=step_exec.id,
                project_id=project_id,
                preview_only=False
            )
            
            # Handle failure
            if not result.get("success"):
                if step.on_failure == "pause":
                    execution.status = WorkflowExecutionStatus.PAUSED_FAILURE.value
                    execution.paused_at = datetime.utcnow()
                    execution.failed_steps += 1
                    self.db.commit()
                    
                    return {
                        "execution_id": execution.id,
                        "status": "paused_failure",
                        "message": f"Step failed: {step.name}",
                        "error": result
                    }
                    
                elif step.on_failure == "skip":
                    step_exec.status = StepExecutionStatus.SKIPPED.value
                    execution.skipped_steps += 1
                    
                elif step.on_failure == "abort":
                    execution.status = WorkflowExecutionStatus.FAILED.value
                    execution.completed_at = datetime.utcnow()
                    execution.failed_steps += 1
                    self.db.commit()
                    
                    return {
                        "execution_id": execution.id,
                        "status": "failed",
                        "message": f"Workflow aborted due to step failure: {step.name}",
                        "error": result
                    }
            else:
                execution.completed_steps += 1
            
            self.db.commit()
        
        # All steps completed
        execution.status = WorkflowExecutionStatus.COMPLETED.value
        execution.completed_at = datetime.utcnow()
        self.db.commit()
        
        return {
            "execution_id": execution.id,
            "status": "completed",
            "message": "Workflow completed successfully",
            "summary": {
                "completed": execution.completed_steps,
                "failed": execution.failed_steps,
                "skipped": execution.skipped_steps
            }
        }
