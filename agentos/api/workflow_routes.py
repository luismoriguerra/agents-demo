"""
Workflow API Routes - Preview, execution, and status endpoints.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


# ============================================================================
# Pydantic Models
# ============================================================================

class WorkflowPreviewRequest(BaseModel):
    membership_id: int
    triggered_by: str = "system"


class WorkflowPreviewResponse(BaseModel):
    execution_id: int
    membership: Dict[str, Any]
    workflow_preview: Dict[str, Any]
    generated_at: str


class WorkflowConfirmRequest(BaseModel):
    confirmed: bool = True


class WorkflowExecuteRequest(BaseModel):
    pass  # No additional fields needed


class WorkflowStatusResponse(BaseModel):
    execution_id: int
    status: str
    progress: Dict[str, int]
    step_statuses: Dict[str, int]
    pending_approvals: List[Dict[str, Any]]
    failed_steps: List[Dict[str, Any]]
    can_resume: bool
    resume_options: List[str]


class WorkflowResumeRequest(BaseModel):
    resume_mode: str = "continue"  # continue, retry_failed, skip_failed, restart


# ============================================================================
# Dependency for Database Session
# ============================================================================

def get_db():
    """Get database session. Override this in your app."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    engine = create_engine("postgresql+psycopg://ai:ai@localhost:5532/ai")
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# Workflow Endpoints
# ============================================================================

@router.post("/preview", response_model=WorkflowPreviewResponse)
def generate_preview(request: WorkflowPreviewRequest, db: Session = Depends(get_db)):
    """
    Generate a preview of the workflow for a membership.
    
    This validates all steps without executing them and returns
    what would happen during execution.
    """
    from services.workflow_executor import WorkflowExecutor
    from tools.tool_config_resolver import ToolConfigResolver
    
    resolver = ToolConfigResolver(db)
    executor = WorkflowExecutor(db, resolver)
    
    result = executor.generate_full_preview(request.membership_id)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return WorkflowPreviewResponse(
        execution_id=result["execution_id"],
        membership=result["membership"],
        workflow_preview={
            "workflow_id": result["workflow"]["id"],
            "workflow_name": result["workflow"]["name"],
            "total_steps": result["workflow"]["total_steps"],
            "steps": result["steps"],
            "summary": result["summary"]
        },
        generated_at=result["generated_at"]
    )


@router.post("/executions/{execution_id}/confirm")
def confirm_execution(
    execution_id: int,
    request: WorkflowConfirmRequest,
    db: Session = Depends(get_db)
):
    """
    Confirm or cancel a previewed workflow execution.
    
    Must be called after preview to start execution.
    """
    from models import WorkflowExecution, WorkflowExecutionStatus
    
    execution = db.query(WorkflowExecution).filter(
        WorkflowExecution.id == execution_id
    ).first()
    
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    if execution.status != WorkflowExecutionStatus.PREVIEW.value:
        raise HTTPException(
            status_code=400,
            detail=f"Execution is not in preview status (current: {execution.status})"
        )
    
    if request.confirmed:
        execution.status = WorkflowExecutionStatus.PENDING.value
        message = "Workflow confirmed and ready to execute"
    else:
        execution.status = WorkflowExecutionStatus.CANCELLED.value
        message = "Workflow cancelled"
    
    db.commit()
    
    return {
        "execution_id": execution.id,
        "status": execution.status,
        "message": message
    }


@router.post("/executions/{execution_id}/execute")
def execute_workflow(execution_id: int, db: Session = Depends(get_db)):
    """
    Execute a confirmed workflow.
    
    Processes steps sequentially, pausing for approvals or failures as needed.
    """
    from services.workflow_executor import WorkflowExecutor
    from tools.tool_config_resolver import ToolConfigResolver
    from models import WorkflowExecution, WorkflowExecutionStatus
    
    execution = db.query(WorkflowExecution).filter(
        WorkflowExecution.id == execution_id
    ).first()
    
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    valid_statuses = [
        WorkflowExecutionStatus.PENDING.value,
        WorkflowExecutionStatus.PAUSED_APPROVAL.value,
        WorkflowExecutionStatus.PAUSED_FAILURE.value
    ]
    
    if execution.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot execute workflow in status: {execution.status}"
        )
    
    resolver = ToolConfigResolver(db)
    executor = WorkflowExecutor(db, resolver)
    
    result = executor.execute_workflow(execution_id)
    
    return result


@router.get("/executions/{execution_id}", response_model=WorkflowStatusResponse)
def get_execution_status(execution_id: int, db: Session = Depends(get_db)):
    """Get detailed status of a workflow execution."""
    from models import WorkflowExecution, WorkflowExecutionStatus
    
    execution = db.query(WorkflowExecution).filter(
        WorkflowExecution.id == execution_id
    ).first()
    
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    # Build step status counts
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
    if execution.status in [
        WorkflowExecutionStatus.PAUSED_FAILURE.value,
        WorkflowExecutionStatus.PARTIALLY_COMPLETE.value
    ]:
        resume_options = ["continue", "retry_failed", "skip_failed", "restart"]
    elif execution.status == WorkflowExecutionStatus.PAUSED_APPROVAL.value:
        resume_options = ["wait_for_approval"]
    
    return WorkflowStatusResponse(
        execution_id=execution.id,
        status=execution.status,
        progress={
            "total": execution.total_steps,
            "completed": execution.completed_steps,
            "failed": execution.failed_steps,
            "skipped": execution.skipped_steps
        },
        step_statuses=step_statuses,
        pending_approvals=pending_approvals,
        failed_steps=failed_steps,
        can_resume=execution.status in [
            WorkflowExecutionStatus.PAUSED_FAILURE.value,
            WorkflowExecutionStatus.PAUSED_APPROVAL.value,
            WorkflowExecutionStatus.PARTIALLY_COMPLETE.value
        ],
        resume_options=resume_options
    )


@router.post("/executions/{execution_id}/resume")
def resume_execution(
    execution_id: int,
    request: WorkflowResumeRequest,
    db: Session = Depends(get_db)
):
    """
    Resume a paused or failed workflow.
    
    Resume modes:
    - continue: Continue from current step
    - retry_failed: Retry only failed steps
    - skip_failed: Skip failed steps, continue with remaining
    - restart: Restart entire workflow from beginning
    """
    from tools.workflow_recovery_tools import WorkflowRecoveryTools
    
    recovery_tools = WorkflowRecoveryTools(db_session=db)
    result = recovery_tools.resume_workflow(execution_id, request.resume_mode)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/executions/{execution_id}/cancel")
def cancel_execution(
    execution_id: int,
    reason: str,
    cancelled_by: str,
    db: Session = Depends(get_db)
):
    """Cancel a workflow execution."""
    from tools.workflow_recovery_tools import WorkflowRecoveryTools
    
    recovery_tools = WorkflowRecoveryTools(db_session=db)
    result = recovery_tools.cancel_workflow(execution_id, reason, cancelled_by)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.get("/executions")
def list_executions(
    membership_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List workflow executions with optional filters."""
    from models import WorkflowExecution
    
    query = db.query(WorkflowExecution)
    
    if membership_id:
        query = query.filter(WorkflowExecution.membership_id == membership_id)
    if status:
        query = query.filter(WorkflowExecution.status == status)
    
    executions = query.order_by(
        WorkflowExecution.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return [
        {
            "id": e.id,
            "membership_id": e.membership_id,
            "workflow_name": e.workflow.name,
            "status": e.status,
            "progress": {
                "completed": e.completed_steps,
                "failed": e.failed_steps,
                "skipped": e.skipped_steps,
                "total": e.total_steps
            },
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "company": e.membership.company.name,
            "project": e.membership.project.name,
            "tier": e.membership.tier.name
        }
        for e in executions
    ]


@router.post("/steps/{step_execution_id}/retry")
def retry_step(
    step_execution_id: int,
    force: bool = False,
    db: Session = Depends(get_db)
):
    """Manually retry a specific step."""
    from tools.workflow_recovery_tools import WorkflowRecoveryTools
    
    recovery_tools = WorkflowRecoveryTools(db_session=db)
    result = recovery_tools.retry_step(step_execution_id, force)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/steps/{step_execution_id}/skip")
def skip_step(
    step_execution_id: int,
    reason: str,
    db: Session = Depends(get_db)
):
    """Manually skip a step and continue workflow."""
    from tools.workflow_recovery_tools import WorkflowRecoveryTools
    
    recovery_tools = WorkflowRecoveryTools(db_session=db)
    result = recovery_tools.skip_step(step_execution_id, reason)
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result
