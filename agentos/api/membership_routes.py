"""
Membership API Routes - CRUD operations for companies, contacts, and memberships.
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/memberships", tags=["memberships"])


# ============================================================================
# Pydantic Models
# ============================================================================

class CompanyCreate(BaseModel):
    name: str
    domain: str
    logo_url: Optional[str] = None


class CompanyResponse(BaseModel):
    id: int
    name: str
    domain: str
    logo_url: Optional[str]
    contact_count: int = 0
    membership_count: int = 0

    class Config:
        from_attributes = True


class ContactCreate(BaseModel):
    company_id: int
    name: str
    email: EmailStr
    role: str
    phone: Optional[str] = None


class ContactResponse(BaseModel):
    id: int
    company_id: int
    name: str
    email: str
    role: str
    phone: Optional[str]
    slack_user_id: Optional[str]
    hubspot_contact_id: Optional[str]

    class Config:
        from_attributes = True


class MembershipCreate(BaseModel):
    company_id: int
    project_id: int
    tier_id: int
    start_date: date
    end_date: Optional[date] = None


class MembershipResponse(BaseModel):
    id: int
    company_id: int
    project_id: int
    tier_id: int
    status: str
    start_date: date
    end_date: Optional[date]
    company_name: Optional[str] = None
    project_name: Optional[str] = None
    tier_name: Optional[str] = None

    class Config:
        from_attributes = True


class TierResponse(BaseModel):
    id: int
    name: str
    level: int
    price_annual: float
    features: dict

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    tiers: List[TierResponse] = []

    class Config:
        from_attributes = True


# ============================================================================
# Dependency for Database Session
# ============================================================================

def get_db():
    """Get database session. Override this in your app."""
    # This should be replaced with actual database session creation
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
# Company Endpoints
# ============================================================================

@router.post("/companies", response_model=CompanyResponse)
def create_company(company: CompanyCreate, db: Session = Depends(get_db)):
    """Create a new company."""
    from datetime import datetime
    from models import Company
    
    db_company = Company(
        name=company.name,
        domain=company.domain,
        logo_url=company.logo_url,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_company)
    db.commit()
    db.refresh(db_company)
    
    return CompanyResponse(
        id=db_company.id,
        name=db_company.name,
        domain=db_company.domain,
        logo_url=db_company.logo_url,
        contact_count=0,
        membership_count=0
    )


@router.get("/companies", response_model=List[CompanyResponse])
def list_companies(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List all companies."""
    from models import Company
    
    companies = db.query(Company).offset(skip).limit(limit).all()
    return [
        CompanyResponse(
            id=c.id,
            name=c.name,
            domain=c.domain,
            logo_url=c.logo_url,
            contact_count=len(c.contacts) if c.contacts else 0,
            membership_count=len(c.memberships) if c.memberships else 0
        )
        for c in companies
    ]


@router.get("/companies/{company_id}", response_model=CompanyResponse)
def get_company(company_id: int, db: Session = Depends(get_db)):
    """Get a company by ID."""
    from models import Company
    
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    return CompanyResponse(
        id=company.id,
        name=company.name,
        domain=company.domain,
        logo_url=company.logo_url,
        contact_count=len(company.contacts) if company.contacts else 0,
        membership_count=len(company.memberships) if company.memberships else 0
    )


# ============================================================================
# Contact Endpoints
# ============================================================================

@router.post("/contacts", response_model=ContactResponse)
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):
    """Create a new contact for a company."""
    from datetime import datetime
    from models import Contact, Company
    
    # Verify company exists
    company = db.query(Company).filter(Company.id == contact.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    db_contact = Contact(
        company_id=contact.company_id,
        name=contact.name,
        email=contact.email,
        role=contact.role,
        phone=contact.phone,
        created_at=datetime.utcnow()
    )
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    
    return ContactResponse(
        id=db_contact.id,
        company_id=db_contact.company_id,
        name=db_contact.name,
        email=db_contact.email,
        role=db_contact.role,
        phone=db_contact.phone,
        slack_user_id=db_contact.slack_user_id,
        hubspot_contact_id=db_contact.hubspot_contact_id
    )


@router.get("/companies/{company_id}/contacts", response_model=List[ContactResponse])
def list_contacts_for_company(company_id: int, db: Session = Depends(get_db)):
    """List all contacts for a company."""
    from models import Contact
    
    contacts = db.query(Contact).filter(Contact.company_id == company_id).all()
    return [
        ContactResponse(
            id=c.id,
            company_id=c.company_id,
            name=c.name,
            email=c.email,
            role=c.role,
            phone=c.phone,
            slack_user_id=c.slack_user_id,
            hubspot_contact_id=c.hubspot_contact_id
        )
        for c in contacts
    ]


# ============================================================================
# Project & Tier Endpoints
# ============================================================================

@router.get("/projects", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    """List all projects with their tiers."""
    from models import Project
    
    projects = db.query(Project).all()
    return [
        ProjectResponse(
            id=p.id,
            name=p.name,
            description=p.description,
            tiers=[
                TierResponse(
                    id=t.id,
                    name=t.name,
                    level=t.level,
                    price_annual=float(t.price_annual),
                    features=t.features
                )
                for t in sorted(p.tiers, key=lambda x: x.level)
            ]
        )
        for p in projects
    ]


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Get a project by ID with its tiers."""
    from models import Project
    
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        tiers=[
            TierResponse(
                id=t.id,
                name=t.name,
                level=t.level,
                price_annual=float(t.price_annual),
                features=t.features
            )
            for t in sorted(project.tiers, key=lambda x: x.level)
        ]
    )


@router.get("/projects/{project_id}/tiers", response_model=List[TierResponse])
def list_tiers_for_project(project_id: int, db: Session = Depends(get_db)):
    """List all tiers for a project."""
    from models import MembershipTier
    
    tiers = db.query(MembershipTier).filter(
        MembershipTier.project_id == project_id
    ).order_by(MembershipTier.level).all()
    
    return [
        TierResponse(
            id=t.id,
            name=t.name,
            level=t.level,
            price_annual=float(t.price_annual),
            features=t.features
        )
        for t in tiers
    ]


# ============================================================================
# Membership Endpoints
# ============================================================================

@router.post("/", response_model=MembershipResponse)
def create_membership(membership: MembershipCreate, db: Session = Depends(get_db)):
    """Create a new membership."""
    from datetime import datetime
    from models import CompanyMembership, Company, Project, MembershipTier
    
    # Verify entities exist
    company = db.query(Company).filter(Company.id == membership.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    project = db.query(Project).filter(Project.id == membership.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    tier = db.query(MembershipTier).filter(MembershipTier.id == membership.tier_id).first()
    if not tier:
        raise HTTPException(status_code=404, detail="Tier not found")
    
    db_membership = CompanyMembership(
        company_id=membership.company_id,
        project_id=membership.project_id,
        tier_id=membership.tier_id,
        status="pending",
        start_date=membership.start_date,
        end_date=membership.end_date,
        created_at=datetime.utcnow()
    )
    db.add(db_membership)
    db.commit()
    db.refresh(db_membership)
    
    return MembershipResponse(
        id=db_membership.id,
        company_id=db_membership.company_id,
        project_id=db_membership.project_id,
        tier_id=db_membership.tier_id,
        status=db_membership.status,
        start_date=db_membership.start_date,
        end_date=db_membership.end_date,
        company_name=company.name,
        project_name=project.name,
        tier_name=tier.name
    )


@router.get("/", response_model=List[MembershipResponse])
def list_memberships(
    company_id: Optional[int] = None,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List memberships with optional filters."""
    from models import CompanyMembership
    
    query = db.query(CompanyMembership)
    
    if company_id:
        query = query.filter(CompanyMembership.company_id == company_id)
    if project_id:
        query = query.filter(CompanyMembership.project_id == project_id)
    if status:
        query = query.filter(CompanyMembership.status == status)
    
    memberships = query.offset(skip).limit(limit).all()
    
    return [
        MembershipResponse(
            id=m.id,
            company_id=m.company_id,
            project_id=m.project_id,
            tier_id=m.tier_id,
            status=m.status,
            start_date=m.start_date,
            end_date=m.end_date,
            company_name=m.company.name,
            project_name=m.project.name,
            tier_name=m.tier.name
        )
        for m in memberships
    ]


@router.get("/{membership_id}", response_model=MembershipResponse)
def get_membership(membership_id: int, db: Session = Depends(get_db)):
    """Get a membership by ID."""
    from models import CompanyMembership
    
    membership = db.query(CompanyMembership).filter(
        CompanyMembership.id == membership_id
    ).first()
    
    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")
    
    return MembershipResponse(
        id=membership.id,
        company_id=membership.company_id,
        project_id=membership.project_id,
        tier_id=membership.tier_id,
        status=membership.status,
        start_date=membership.start_date,
        end_date=membership.end_date,
        company_name=membership.company.name,
        project_name=membership.project.name,
        tier_name=membership.tier.name
    )


@router.patch("/{membership_id}/status")
def update_membership_status(
    membership_id: int,
    status: str,
    db: Session = Depends(get_db)
):
    """Update a membership's status."""
    from models import CompanyMembership
    
    membership = db.query(CompanyMembership).filter(
        CompanyMembership.id == membership_id
    ).first()
    
    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")
    
    valid_statuses = ["pending", "active", "expired", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    membership.status = status
    db.commit()
    
    return {"membership_id": membership_id, "status": status, "updated": True}
