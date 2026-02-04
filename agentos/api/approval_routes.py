"""
Approval API Routes - Human approval workflow endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


# ============================================================================
# Pydantic Models
# ============================================================================

class ApprovalResponse(BaseModel):
    approval_id: int
    step_execution_id: int
    step_name: str
    step_type: str
    company: str
    project: str
    tier: str
    requested_at: Optional[str]
    expires_at: Optional[str]
    is_expired: bool
    approval_context: dict
    status: str


class ApprovalDecisionRequest(BaseModel):
    approved: bool
    reason: Optional[str] = None
    decided_by: str


class ApprovalListResponse(BaseModel):
    approvals: List[ApprovalResponse]
    total: int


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
# Approval Endpoints
# ============================================================================

@router.get("/pending", response_model=ApprovalListResponse)
def list_pending_approvals(
    project_id: Optional[int] = None,
    approver_role: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    List all pending approval requests.
    
    Optionally filter by project or approver role.
    """
    from services.approval_service import ApprovalService
    
    approval_service = ApprovalService(db)
    approvals = approval_service.get_pending_approvals(
        project_id=project_id,
        approver_role=approver_role,
        limit=limit
    )
    
    return ApprovalListResponse(
        approvals=[
            ApprovalResponse(
                approval_id=a["approval_id"],
                step_execution_id=a["step_execution_id"],
                step_name=a["step_name"],
                step_type=a["step_type"],
                company=a["company"],
                project=a["project"],
                tier=a["tier"],
                requested_at=a["requested_at"],
                expires_at=a["expires_at"],
                is_expired=a["is_expired"],
                approval_context=a["approval_context"],
                status="pending"
            )
            for a in approvals[skip:skip+limit]
        ],
        total=len(approvals)
    )


@router.get("/{approval_id}", response_model=ApprovalResponse)
def get_approval(approval_id: int, db: Session = Depends(get_db)):
    """Get a specific approval request by ID."""
    from datetime import datetime
    from models import StepApproval
    
    approval = db.query(StepApproval).filter(
        StepApproval.id == approval_id
    ).first()
    
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    step_exec = approval.step_execution
    execution = step_exec.execution
    membership = execution.membership
    
    return ApprovalResponse(
        approval_id=approval.id,
        step_execution_id=step_exec.id,
        step_name=step_exec.step.name,
        step_type=step_exec.step.step_type,
        company=membership.company.name,
        project=membership.project.name,
        tier=membership.tier.name,
        requested_at=approval.requested_at.isoformat() if approval.requested_at else None,
        expires_at=approval.expires_at.isoformat() if approval.expires_at else None,
        is_expired=approval.expires_at and approval.expires_at < datetime.utcnow(),
        approval_context=approval.approval_context,
        status=approval.status
    )


@router.post("/{approval_id}/decide")
def decide_approval(
    approval_id: int,
    request: ApprovalDecisionRequest,
    db: Session = Depends(get_db)
):
    """
    Approve or reject an approval request.
    
    For rejections, a reason is required.
    """
    from services.approval_service import ApprovalService
    
    if not request.approved and not request.reason:
        raise HTTPException(
            status_code=400,
            detail="Reason is required when rejecting an approval"
        )
    
    approval_service = ApprovalService(db)
    
    if request.approved:
        result = approval_service.approve(
            approval_id=approval_id,
            approved_by=request.decided_by,
            reason=request.reason
        )
    else:
        result = approval_service.reject(
            approval_id=approval_id,
            rejected_by=request.decided_by,
            reason=request.reason
        )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/{approval_id}/approve")
def approve_request(
    approval_id: int,
    approved_by: str,
    reason: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Shortcut endpoint to approve a request."""
    from services.approval_service import ApprovalService
    
    approval_service = ApprovalService(db)
    result = approval_service.approve(
        approval_id=approval_id,
        approved_by=approved_by,
        reason=reason
    )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/{approval_id}/reject")
def reject_request(
    approval_id: int,
    rejected_by: str,
    reason: str,
    db: Session = Depends(get_db)
):
    """Shortcut endpoint to reject a request."""
    from services.approval_service import ApprovalService
    
    if not reason:
        raise HTTPException(status_code=400, detail="Reason is required for rejection")
    
    approval_service = ApprovalService(db)
    result = approval_service.reject(
        approval_id=approval_id,
        rejected_by=rejected_by,
        reason=reason
    )
    
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return result


@router.post("/{approval_id}/remind")
def send_reminder(approval_id: int, db: Session = Depends(get_db)):
    """Send a reminder notification for a pending approval."""
    from services.notification_service import NotificationService
    from models import StepApproval, ApprovalStatus
    
    approval = db.query(StepApproval).filter(
        StepApproval.id == approval_id
    ).first()
    
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    if approval.status != ApprovalStatus.PENDING.value:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot send reminder for approval in status: {approval.status}"
        )
    
    notification_service = NotificationService(db)
    result = notification_service.send_reminder(approval_id)
    
    return result


@router.post("/expire-stale")
def expire_stale_approvals(db: Session = Depends(get_db)):
    """
    Expire all stale approval requests.
    
    This should be called periodically (e.g., via cron job) to clean up
    expired approval requests.
    """
    from services.approval_service import ApprovalService
    
    approval_service = ApprovalService(db)
    result = approval_service.expire_stale_approvals()
    
    return result
