"""
MembershipTools - CRUD operations for companies, contacts, and memberships.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class MembershipTools(Toolkit):
    """
    Tools for managing company memberships, companies, and contacts.
    
    Used by the MembershipRegistrationAgent to handle company onboarding.
    """

    def __init__(self, db_session=None):
        super().__init__(name="membership_tools")
        self.db = db_session
        self.register(self.create_company)
        self.register(self.get_company)
        self.register(self.list_companies)
        self.register(self.create_contact)
        self.register(self.get_contacts_for_company)
        self.register(self.create_membership)
        self.register(self.get_membership)
        self.register(self.list_memberships)
        self.register(self.get_available_tiers)
        self.register(self.get_project_details)

    @tool(description="Create a new company")
    def create_company(
        self,
        name: str,
        domain: str,
        logo_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new company in the system.
        
        Args:
            name: Company name (e.g., "Intel")
            domain: Company domain (e.g., "intel.com")
            logo_url: Optional URL to company logo
            
        Returns:
            Created company data with ID
        """
        from models import Company
        
        company = Company(
            name=name,
            domain=domain,
            logo_url=logo_url,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        if self.db:
            self.db.add(company)
            self.db.commit()
            self.db.refresh(company)
            
            return {
                "id": company.id,
                "name": company.name,
                "domain": company.domain,
                "logo_url": company.logo_url,
                "created_at": company.created_at.isoformat()
            }
        
        return {
            "status": "preview",
            "message": f"Would create company: {name} ({domain})"
        }

    @tool(description="Get company by ID")
    def get_company(self, company_id: int) -> Dict[str, Any]:
        """
        Retrieve a company by its ID.
        
        Args:
            company_id: The company's ID
            
        Returns:
            Company data or error message
        """
        from models import Company
        
        if self.db:
            company = self.db.query(Company).filter(Company.id == company_id).first()
            if company:
                return {
                    "id": company.id,
                    "name": company.name,
                    "domain": company.domain,
                    "logo_url": company.logo_url,
                    "created_at": company.created_at.isoformat() if company.created_at else None,
                    "contact_count": len(company.contacts) if company.contacts else 0,
                    "membership_count": len(company.memberships) if company.memberships else 0
                }
            return {"error": f"Company with ID {company_id} not found"}
        
        return {"error": "Database session not available"}

    @tool(description="List all companies")
    def list_companies(
        self,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        List all companies with pagination.
        
        Args:
            limit: Maximum number of companies to return
            offset: Number of companies to skip
            
        Returns:
            List of company data
        """
        from models import Company
        
        if self.db:
            companies = self.db.query(Company).offset(offset).limit(limit).all()
            return [
                {
                    "id": c.id,
                    "name": c.name,
                    "domain": c.domain,
                    "contact_count": len(c.contacts) if c.contacts else 0
                }
                for c in companies
            ]
        
        return []

    @tool(description="Create a new contact for a company")
    def create_contact(
        self,
        company_id: int,
        name: str,
        email: str,
        role: str,
        phone: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new contact for a company.
        
        Args:
            company_id: The company's ID
            name: Contact's full name
            email: Contact's email address
            role: Contact's role (primary, technical, billing)
            phone: Optional phone number for WhatsApp
            
        Returns:
            Created contact data with ID
        """
        from models import Contact
        
        contact = Contact(
            company_id=company_id,
            name=name,
            email=email,
            role=role,
            phone=phone,
            created_at=datetime.utcnow()
        )
        
        if self.db:
            self.db.add(contact)
            self.db.commit()
            self.db.refresh(contact)
            
            return {
                "id": contact.id,
                "company_id": contact.company_id,
                "name": contact.name,
                "email": contact.email,
                "role": contact.role,
                "phone": contact.phone
            }
        
        return {
            "status": "preview",
            "message": f"Would create contact: {name} ({email}) as {role}"
        }

    @tool(description="Get all contacts for a company")
    def get_contacts_for_company(self, company_id: int) -> List[Dict[str, Any]]:
        """
        Get all contacts for a specific company.
        
        Args:
            company_id: The company's ID
            
        Returns:
            List of contact data
        """
        from models import Contact
        
        if self.db:
            contacts = self.db.query(Contact).filter(Contact.company_id == company_id).all()
            return [
                {
                    "id": c.id,
                    "name": c.name,
                    "email": c.email,
                    "role": c.role,
                    "phone": c.phone,
                    "slack_user_id": c.slack_user_id,
                    "hubspot_contact_id": c.hubspot_contact_id
                }
                for c in contacts
            ]
        
        return []

    @tool(description="Create a new membership for a company")
    def create_membership(
        self,
        company_id: int,
        project_id: int,
        tier_id: int,
        start_date: str,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new membership for a company to a project tier.
        
        Args:
            company_id: The company's ID
            project_id: The project's ID
            tier_id: The membership tier's ID
            start_date: Membership start date (YYYY-MM-DD)
            end_date: Optional membership end date (YYYY-MM-DD)
            
        Returns:
            Created membership data with ID
        """
        from models import CompanyMembership
        
        membership = CompanyMembership(
            company_id=company_id,
            project_id=project_id,
            tier_id=tier_id,
            status="pending",
            start_date=date.fromisoformat(start_date),
            end_date=date.fromisoformat(end_date) if end_date else None,
            created_at=datetime.utcnow()
        )
        
        if self.db:
            self.db.add(membership)
            self.db.commit()
            self.db.refresh(membership)
            
            return {
                "id": membership.id,
                "company_id": membership.company_id,
                "project_id": membership.project_id,
                "tier_id": membership.tier_id,
                "status": membership.status,
                "start_date": membership.start_date.isoformat(),
                "end_date": membership.end_date.isoformat() if membership.end_date else None
            }
        
        return {
            "status": "preview",
            "message": f"Would create membership for company {company_id} to project {project_id} tier {tier_id}"
        }

    @tool(description="Get membership by ID")
    def get_membership(self, membership_id: int) -> Dict[str, Any]:
        """
        Retrieve a membership by its ID with full details.
        
        Args:
            membership_id: The membership's ID
            
        Returns:
            Membership data with company, project, and tier details
        """
        from models import CompanyMembership
        
        if self.db:
            membership = self.db.query(CompanyMembership).filter(
                CompanyMembership.id == membership_id
            ).first()
            
            if membership:
                return {
                    "id": membership.id,
                    "company": {
                        "id": membership.company.id,
                        "name": membership.company.name,
                        "domain": membership.company.domain
                    },
                    "project": {
                        "id": membership.project.id,
                        "name": membership.project.name
                    },
                    "tier": {
                        "id": membership.tier.id,
                        "name": membership.tier.name,
                        "level": membership.tier.level
                    },
                    "status": membership.status,
                    "start_date": membership.start_date.isoformat(),
                    "end_date": membership.end_date.isoformat() if membership.end_date else None,
                    "workflow_executions_count": len(membership.workflow_executions) if membership.workflow_executions else 0
                }
            
            return {"error": f"Membership with ID {membership_id} not found"}
        
        return {"error": "Database session not available"}

    @tool(description="List memberships with optional filters")
    def list_memberships(
        self,
        company_id: Optional[int] = None,
        project_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List memberships with optional filters.
        
        Args:
            company_id: Filter by company ID
            project_id: Filter by project ID
            status: Filter by status (pending, active, expired, cancelled)
            limit: Maximum number of memberships to return
            
        Returns:
            List of membership data
        """
        from models import CompanyMembership
        
        if self.db:
            query = self.db.query(CompanyMembership)
            
            if company_id:
                query = query.filter(CompanyMembership.company_id == company_id)
            if project_id:
                query = query.filter(CompanyMembership.project_id == project_id)
            if status:
                query = query.filter(CompanyMembership.status == status)
            
            memberships = query.limit(limit).all()
            
            return [
                {
                    "id": m.id,
                    "company_name": m.company.name,
                    "project_name": m.project.name,
                    "tier_name": m.tier.name,
                    "status": m.status,
                    "start_date": m.start_date.isoformat()
                }
                for m in memberships
            ]
        
        return []

    @tool(description="Get available membership tiers for a project")
    def get_available_tiers(self, project_id: int) -> List[Dict[str, Any]]:
        """
        Get all available membership tiers for a project.
        
        Args:
            project_id: The project's ID
            
        Returns:
            List of tier data with features and pricing
        """
        from models import MembershipTier
        
        if self.db:
            tiers = self.db.query(MembershipTier).filter(
                MembershipTier.project_id == project_id
            ).order_by(MembershipTier.level).all()
            
            return [
                {
                    "id": t.id,
                    "name": t.name,
                    "level": t.level,
                    "price_annual": float(t.price_annual),
                    "features": t.features
                }
                for t in tiers
            ]
        
        return []

    @tool(description="Get project details including tiers")
    def get_project_details(self, project_id: int) -> Dict[str, Any]:
        """
        Get project details including available tiers and tool configs.
        
        Args:
            project_id: The project's ID
            
        Returns:
            Project data with tiers and configured tools
        """
        from models import Project
        
        if self.db:
            project = self.db.query(Project).filter(Project.id == project_id).first()
            
            if project:
                return {
                    "id": project.id,
                    "name": project.name,
                    "description": project.description,
                    "tiers": [
                        {
                            "id": t.id,
                            "name": t.name,
                            "level": t.level,
                            "price_annual": float(t.price_annual)
                        }
                        for t in sorted(project.tiers, key=lambda x: x.level)
                    ],
                    "configured_tools": [
                        {
                            "tool_type": tc.tool_type,
                            "is_enabled": tc.is_enabled,
                            "validation_status": tc.validation_status
                        }
                        for tc in project.tool_configs
                    ]
                }
            
            return {"error": f"Project with ID {project_id} not found"}
        
        return {"error": "Database session not available"}
