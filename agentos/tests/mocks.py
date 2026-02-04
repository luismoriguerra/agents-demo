"""
Mock Tools for Scenario Testing

These mock tools return predictable data that matches the test expectations,
allowing scenario tests to pass without requiring real database or API connections.
"""

from datetime import datetime, date
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class MockMembershipTools(Toolkit):
    """
    Mock MembershipTools that returns predictable data for testing.
    
    Simulates:
    - PyTorch project with Gold ($50,000/year) and Platinum ($100,000/year) tiers
    - Intel company with 3 contacts
    - Active membership for Intel -> PyTorch Gold
    """

    def __init__(self):
        super().__init__(name="membership_tools")
        self.register(self.create_company)
        self.register(self.get_company)
        self.register(self.search_company_by_name)
        self.register(self.list_companies)
        self.register(self.create_contact)
        self.register(self.get_contacts_for_company)
        self.register(self.create_membership)
        self.register(self.get_membership)
        self.register(self.list_memberships)
        self.register(self.get_available_tiers)
        self.register(self.get_project_details)
        self.register(self.search_projects)

    @tool(description="Search for projects by name")
    def search_projects(self, name: str) -> List[Dict[str, Any]]:
        """Search for projects by name."""
        name_lower = name.lower()
        projects = [
            {"id": 1, "name": "PyTorch", "description": "Open source ML framework"}
        ]
        return [p for p in projects if name_lower in p["name"].lower()]

    @tool(description="Create a new company")
    def create_company(
        self,
        name: str,
        domain: str,
        logo_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new company in the system."""
        return {
            "id": 1,
            "name": name,
            "domain": domain,
            "logo_url": logo_url,
            "created_at": datetime.utcnow().isoformat(),
            "status": "created"
        }

    @tool(description="Get company by ID")
    def get_company(self, company_id: int) -> Dict[str, Any]:
        """Retrieve a company by its ID."""
        if company_id == 1:
            return {
                "id": 1,
                "name": "Intel",
                "domain": "intel.com",
                "logo_url": None,
                "contact_count": 3,
                "membership_count": 1
            }
        return {"error": f"Company with ID {company_id} not found"}

    @tool(description="Search for a company by name")
    def search_company_by_name(self, name: str) -> Dict[str, Any]:
        """Search for a company by name."""
        name_lower = name.lower()
        if "intel" in name_lower:
            return {
                "found": True,
                "company": {
                    "id": 1,
                    "name": "Intel",
                    "domain": "intel.com",
                    "contact_count": 3,
                    "memberships": [
                        {
                            "id": 1,
                            "project_name": "PyTorch",
                            "tier_name": "Gold",
                            "status": "active"
                        }
                    ]
                }
            }
        return {"found": False, "message": f"No company found with name '{name}'"}

    @tool(description="List all companies")
    def list_companies(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List all companies."""
        return [
            {"id": 1, "name": "Intel", "domain": "intel.com", "contact_count": 3}
        ]

    @tool(description="Create a new contact for a company")
    def create_contact(
        self,
        company_id: int,
        name: str,
        email: str,
        role: str,
        phone: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new contact for a company."""
        return {
            "id": 100,
            "company_id": company_id,
            "name": name,
            "email": email,
            "role": role,
            "phone": phone,
            "status": "created",
            "workflow_actions": self._get_role_actions(role)
        }
    
    def _get_role_actions(self, role: str) -> List[str]:
        """Get workflow actions for a contact role."""
        role_actions = {
            "primary": ["Slack invite", "WhatsApp group", "Welcome email", "Onboarding sequence"],
            "technical": ["Slack invite", "Technical documentation access"],
            "billing": ["Invoice emails", "Payment notifications"]
        }
        return role_actions.get(role, ["General notifications"])

    @tool(description="Get all contacts for a company")
    def get_contacts_for_company(self, company_id: int) -> List[Dict[str, Any]]:
        """Get all contacts for a company."""
        if company_id == 1:
            return [
                {"id": 1, "name": "John Smith", "email": "john.smith@intel.com", "role": "primary", "phone": "+1-555-123-4567"},
                {"id": 2, "name": "Jane Doe", "email": "jane.doe@intel.com", "role": "technical", "phone": None},
                {"id": 3, "name": "Bob Johnson", "email": "bob.johnson@intel.com", "role": "billing", "phone": None}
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
        """Create a new membership."""
        tier_names = {1: "Gold", 2: "Platinum"}
        return {
            "id": 1,
            "company_id": company_id,
            "project_id": project_id,
            "tier_id": tier_id,
            "tier_name": tier_names.get(tier_id, "Unknown"),
            "status": "pending",
            "start_date": start_date,
            "end_date": end_date,
            "message": "Membership created. Run workflow preview to see onboarding steps.",
            "next_step": "Generate workflow preview before execution"
        }

    @tool(description="Get membership by ID")
    def get_membership(self, membership_id: int) -> Dict[str, Any]:
        """Get membership details."""
        if membership_id == 1:
            return {
                "id": 1,
                "company": {"id": 1, "name": "Intel", "domain": "intel.com"},
                "project": {"id": 1, "name": "PyTorch"},
                "tier": {"id": 1, "name": "Gold", "level": 2, "price_annual": 50000.00},
                "status": "active",
                "start_date": "2024-01-01",
                "end_date": "2024-12-31"
            }
        return {"error": f"Membership {membership_id} not found"}

    @tool(description="List memberships with optional filters")
    def list_memberships(
        self,
        company_id: Optional[int] = None,
        project_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List memberships."""
        memberships = [
            {
                "id": 1,
                "company_name": "Intel",
                "project_name": "PyTorch",
                "tier_name": "Gold",
                "status": "active",
                "start_date": "2024-01-01"
            }
        ]
        if company_id and company_id != 1:
            return []
        return memberships

    @tool(description="Get available membership tiers for a project")
    def get_available_tiers(self, project_id: int) -> List[Dict[str, Any]]:
        """Get all available membership tiers for a project."""
        if project_id == 1:
            return [
                {
                    "id": 1,
                    "name": "Gold",
                    "level": 2,
                    "price_annual": 50000.00,
                    "features": {
                        "slack_private_channel": True,
                        "whatsapp_group": True,
                        "hubspot_welcome_sequence": True,
                        "quarterly_reviews": True,
                        "priority_support": True,
                        "early_access": False
                    }
                },
                {
                    "id": 2,
                    "name": "Platinum",
                    "level": 3,
                    "price_annual": 100000.00,
                    "features": {
                        "slack_private_channel": True,
                        "whatsapp_group": True,
                        "hubspot_welcome_sequence": True,
                        "quarterly_reviews": True,
                        "priority_support": True,
                        "early_access": True,
                        "dedicated_support": True,
                        "custom_integrations": True
                    }
                }
            ]
        return []

    @tool(description="Get project details including tiers")
    def get_project_details(self, project_id: int) -> Dict[str, Any]:
        """Get project details with tiers and tool configs."""
        if project_id == 1:
            return {
                "id": 1,
                "name": "PyTorch",
                "description": "Open source machine learning framework",
                "tiers": [
                    {"id": 1, "name": "Gold", "level": 2, "price_annual": 50000.00},
                    {"id": 2, "name": "Platinum", "level": 3, "price_annual": 100000.00}
                ],
                "configured_tools": [
                    {"tool_type": "slack", "is_enabled": True, "validation_status": "valid"},
                    {"tool_type": "whatsapp", "is_enabled": True, "validation_status": "valid"},
                    {"tool_type": "hubspot", "is_enabled": True, "validation_status": "valid"}
                ]
            }
        return {"error": f"Project {project_id} not found"}


class MockSlackToolkit(Toolkit):
    """
    Mock SlackToolkit that returns predictable data for testing.
    
    Simulates:
    - User validation (Intel emails are found, others require invite)
    - Channel invitations (always succeed in preview mode)
    - Channel listings
    """

    def __init__(self):
        super().__init__(name="slack_toolkit")
        self.register(self.validate_user)
        self.register(self.invite_to_channel)
        self.register(self.check_user_in_channel)
        self.register(self.get_channel_info)
        self.register(self.list_channels)
    
    def _validate_email(self, email: str) -> Dict[str, Any]:
        """Internal validation logic."""
        valid_domains = ["intel.com", "google.com", "meta.com"]
        domain = email.split("@")[-1] if "@" in email else ""
        
        if domain in valid_domains:
            return {
                "valid": True,
                "status": "found",
                "email": email,
                "message": f"User {email} found in PyTorch Slack workspace",
                "user_id": f"U{abs(hash(email)) % 1000000:06d}",
                "workspace": "pytorch.slack.com",
                "can_invite": True,
                "is_member": False
            }
        elif "@" in email and "." in domain:
            return {
                "valid": False,
                "status": "not_found",
                "email": email,
                "message": f"User {email} not found in workspace. Email domain {domain} is not recognized.",
                "workspace": "pytorch.slack.com",
                "can_invite": False,
                "suggestion": "Please verify the email address or contact the user to join the workspace first."
            }
        else:
            return {
                "valid": False,
                "status": "invalid_email",
                "email": email,
                "message": f"Invalid email format: {email}",
                "can_invite": False
            }

    @tool(description="Validate if a user can be invited to Slack workspace")
    def validate_user(
        self,
        email: str,
        project_id: int = 1,
        preview_only: bool = True
    ) -> Dict[str, Any]:
        """Validate if a user exists in the Slack workspace."""
        return self._validate_email(email)

    @tool(description="Invite a user to a Slack channel")
    def invite_to_channel(
        self,
        email: str,
        channel_id: str,
        channel_name: Optional[str] = None,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Invite a user to a Slack channel."""
        # Validate user inline
        validation = self._validate_email(email)
        
        if not validation.get("valid"):
            return {
                "success": False,
                "status": "validation_failed",
                "message": validation.get("message"),
                "email": email,
                "channel": channel_name or channel_id
            }
        
        channel_display = channel_name or channel_id
        
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "action": "invite_to_channel",
                "email": email,
                "channel_id": channel_id,
                "channel_name": channel_display,
                "workspace": "pytorch.slack.com",
                "message": f"PREVIEW: Would invite {email} to #{channel_display}",
                "will_execute": False,
                "user_status": validation.get("status"),
                "potential_issues": []
            }
        
        return {
            "success": True,
            "status": "invited",
            "action": "invite_to_channel",
            "email": email,
            "channel_id": channel_id,
            "channel_name": channel_display,
            "workspace": "pytorch.slack.com",
            "message": f"Successfully invited {email} to #{channel_display}",
            "executed_at": datetime.utcnow().isoformat()
        }

    @tool(description="Check if a user is already in a channel")
    def check_user_in_channel(
        self,
        user_id: str,
        channel_id: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Check if a user is already a member of a channel."""
        return {
            "user_id": user_id,
            "channel_id": channel_id,
            "is_member": False,
            "message": "User is not a member of this channel"
        }

    @tool(description="Get information about a Slack channel")
    def get_channel_info(
        self,
        channel_id: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Get information about a Slack channel."""
        channels = {
            "C0123456789": {"name": "pytorch-gold-members", "is_private": True, "member_count": 50},
            "C0123456790": {"name": "pytorch-platinum-members", "is_private": True, "member_count": 25},
            "C0123456791": {"name": "general", "is_private": False, "member_count": 500}
        }
        
        if channel_id in channels:
            info = channels[channel_id]
            return {
                "channel_id": channel_id,
                "name": info["name"],
                "exists": True,
                "is_private": info["is_private"],
                "member_count": info["member_count"],
                "topic": "PyTorch membership channel",
                "purpose": "For project members"
            }
        
        for cid, info in channels.items():
            if channel_id.lower().replace("#", "") == info["name"]:
                return {
                    "channel_id": cid,
                    "name": info["name"],
                    "exists": True,
                    "is_private": info["is_private"],
                    "member_count": info["member_count"]
                }
        
        return {
            "channel_id": channel_id,
            "exists": False,
            "message": f"Channel {channel_id} not found"
        }

    @tool(description="List available channels in the workspace")
    def list_channels(
        self,
        project_id: int = 1,
        include_private: bool = True,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List available channels."""
        return [
            {"channel_id": "C0123456789", "name": "pytorch-gold-members", "is_private": True, "member_count": 50},
            {"channel_id": "C0123456790", "name": "pytorch-platinum-members", "is_private": True, "member_count": 25},
            {"channel_id": "C0123456791", "name": "general", "is_private": False, "member_count": 500}
        ]


class MockWhatsAppToolkit(Toolkit):
    """Mock WhatsAppToolkit for testing."""

    def __init__(self):
        super().__init__(name="whatsapp_toolkit")
        self.register(self.validate_phone_number)
        self.register(self.add_to_group)
        self.register(self.send_message)
        self.register(self.get_group_info)
    
    def _validate_phone(self, phone: str) -> Dict[str, Any]:
        """Internal phone validation."""
        cleaned = "".join(c for c in phone if c.isdigit() or c == "+")
        
        if len(cleaned) < 10:
            return {
                "valid": False,
                "phone": phone,
                "message": "Invalid phone number format. Please provide a valid phone number with country code.",
                "example": "+1-555-123-4567"
            }
        
        return {
            "valid": True,
            "phone": phone,
            "normalized": cleaned,
            "has_whatsapp": True,
            "message": f"Phone {phone} is valid and has WhatsApp"
        }

    @tool(description="Validate a phone number for WhatsApp")
    def validate_phone_number(
        self,
        phone: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Validate a phone number for WhatsApp."""
        return self._validate_phone(phone)

    @tool(description="Add a contact to a WhatsApp group")
    def add_to_group(
        self,
        phone: str,
        group_id: str,
        group_name: Optional[str] = None,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Add a contact to a WhatsApp group."""
        validation = self._validate_phone(phone)
        
        if not validation.get("valid"):
            return {
                "success": False,
                "status": "validation_failed",
                "message": validation.get("message"),
                "phone": phone
            }
        
        group_display = group_name or group_id
        
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "action": "add_to_group",
                "phone": phone,
                "group_id": group_id,
                "group_name": group_display,
                "message": f"PREVIEW: Would add {phone} to group '{group_display}'"
            }
        
        return {
            "success": True,
            "status": "added",
            "phone": phone,
            "group_id": group_id,
            "group_name": group_display,
            "message": f"Successfully added {phone} to group '{group_display}'",
            "executed_at": datetime.utcnow().isoformat()
        }

    @tool(description="Send a WhatsApp message")
    def send_message(
        self,
        phone: str,
        message: str,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Send a WhatsApp message."""
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "phone": phone,
                "message_preview": message[:100] + "..." if len(message) > 100 else message,
                "will_send": False
            }
        
        return {
            "success": True,
            "status": "sent",
            "phone": phone,
            "message_id": "MSG123456",
            "delivered_at": datetime.utcnow().isoformat()
        }

    @tool(description="Get information about a WhatsApp group")
    def get_group_info(
        self,
        group_id: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Get information about a WhatsApp group."""
        return {
            "group_id": group_id,
            "name": "PyTorch Gold Partners",
            "member_count": 45,
            "created_at": "2024-01-01T00:00:00"
        }


class MockHubSpotToolkit(Toolkit):
    """Mock HubSpotToolkit for testing."""

    def __init__(self):
        super().__init__(name="hubspot_toolkit")
        self.register(self.validate_contact)
        self.register(self.create_or_update_contact)
        self.register(self.send_email)
        self.register(self.enroll_in_sequence)
        self.register(self.get_contact)
        self.register(self.get_email_template)
        self.register(self.list_sequences)
    
    def _validate_contact(self, email: str) -> Dict[str, Any]:
        """Internal contact validation."""
        known_contacts = {
            "john.smith@intel.com": {"id": "1001", "name": "John Smith", "subscribed": True},
            "jane.doe@intel.com": {"id": "1002", "name": "Jane Doe", "subscribed": True},
            "bob.johnson@intel.com": {"id": "1003", "name": "Bob Johnson", "subscribed": True},
            "unsubscribed@example.com": {"id": "1004", "name": "Unsubscribed User", "subscribed": False}
        }
        
        if email in known_contacts:
            contact = known_contacts[email]
            return {
                "valid": True,
                "exists": True,
                "email": email,
                "contact_id": contact["id"],
                "name": contact["name"],
                "subscribed": contact["subscribed"],
                "can_email": contact["subscribed"]
            }
        
        return {
            "valid": True,
            "exists": False,
            "email": email,
            "message": "Contact not found in HubSpot, will be created",
            "can_email": True
        }

    @tool(description="Validate a contact in HubSpot")
    def validate_contact(
        self,
        email: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Validate if a contact exists in HubSpot."""
        return self._validate_contact(email)

    @tool(description="Create or update a contact in HubSpot")
    def create_or_update_contact(
        self,
        email: str,
        name: str,
        company: Optional[str] = None,
        phone: Optional[str] = None,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Create or update a contact in HubSpot."""
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "action": "create_or_update",
                "email": email,
                "name": name,
                "message": f"PREVIEW: Would create/update contact {name} ({email})"
            }
        
        return {
            "success": True,
            "status": "created",
            "contact_id": "1010",
            "email": email,
            "name": name,
            "message": f"Contact {name} created/updated successfully"
        }

    @tool(description="Send an email through HubSpot")
    def send_email(
        self,
        email: str,
        template_id: str,
        template_name: Optional[str] = None,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Send an email using a HubSpot template."""
        validation = self._validate_contact(email)
        
        if not validation.get("can_email"):
            return {
                "success": False,
                "status": "cannot_email",
                "email": email,
                "message": f"Cannot email {email}: contact is unsubscribed",
                "reason": "Contact has unsubscribed from emails"
            }
        
        template_display = template_name or f"Template {template_id}"
        
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "action": "send_email",
                "email": email,
                "template_id": template_id,
                "template_name": template_display,
                "message": f"PREVIEW: Would send '{template_display}' email to {email}",
                "will_send": False,
                "warnings": []
            }
        
        return {
            "success": True,
            "status": "sent",
            "email": email,
            "template_id": template_id,
            "message": f"Email '{template_display}' sent to {email}",
            "sent_at": datetime.utcnow().isoformat()
        }

    @tool(description="Enroll a contact in a HubSpot sequence")
    def enroll_in_sequence(
        self,
        email: str,
        sequence_id: str,
        sequence_name: Optional[str] = None,
        project_id: int = 1,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """Enroll a contact in a HubSpot sequence."""
        sequence_display = sequence_name or f"Sequence {sequence_id}"
        
        if preview_only:
            return {
                "success": True,
                "status": "preview",
                "action": "enroll_in_sequence",
                "email": email,
                "sequence_id": sequence_id,
                "sequence_name": sequence_display,
                "message": f"PREVIEW: Would enroll {email} in '{sequence_display}'",
                "warnings": []
            }
        
        return {
            "success": True,
            "status": "enrolled",
            "email": email,
            "sequence_id": sequence_id,
            "message": f"Enrolled {email} in sequence '{sequence_display}'",
            "enrolled_at": datetime.utcnow().isoformat()
        }

    @tool(description="Get contact details from HubSpot")
    def get_contact(
        self,
        email: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Get contact details from HubSpot."""
        return self._validate_contact(email)

    @tool(description="Get email template details")
    def get_email_template(
        self,
        template_id: str,
        project_id: int = 1
    ) -> Dict[str, Any]:
        """Get email template details."""
        templates = {
            "12345678": {"name": "Gold Member Welcome", "subject": "Welcome to PyTorch Gold!"},
            "99999999": {"name": "Platinum Member Welcome", "subject": "Welcome to PyTorch Platinum!"}
        }
        
        if template_id in templates:
            return {
                "template_id": template_id,
                "name": templates[template_id]["name"],
                "subject": templates[template_id]["subject"],
                "exists": True
            }
        
        return {"template_id": template_id, "exists": False}

    @tool(description="List available sequences")
    def list_sequences(
        self,
        project_id: int = 1
    ) -> List[Dict[str, Any]]:
        """List available HubSpot sequences."""
        return [
            {"sequence_id": "87654321", "name": "Gold Onboarding", "steps": 5},
            {"sequence_id": "11111111", "name": "Platinum Onboarding", "steps": 7}
        ]


class MockWorkflowTools(Toolkit):
    """Mock WorkflowTools for testing."""

    def __init__(self):
        super().__init__(name="workflow_tools")
        self.register(self.get_workflow_for_tier)
        self.register(self.generate_workflow_preview)
        self.register(self.get_execution_status)

    @tool(description="Get workflow definition for a membership tier")
    def get_workflow_for_tier(
        self,
        tier_id: int
    ) -> Dict[str, Any]:
        """Get workflow definition for a tier."""
        workflows = {
            1: {
                "id": 1,
                "name": "Gold Member Onboarding",
                "tier": "Gold",
                "steps": [
                    {"order": 1, "name": "Invite to Slack Channel", "type": "slack_invite", "requires_approval": False},
                    {"order": 2, "name": "Add to WhatsApp Group", "type": "whatsapp_add", "requires_approval": False},
                    {"order": 3, "name": "Send Welcome Email", "type": "hubspot_email", "requires_approval": True},
                    {"order": 4, "name": "Enroll in Onboarding Sequence", "type": "hubspot_sequence", "requires_approval": False}
                ]
            },
            2: {
                "id": 2,
                "name": "Platinum Member Onboarding",
                "tier": "Platinum",
                "steps": [
                    {"order": 1, "name": "Invite to Platinum Slack Channel", "type": "slack_invite", "requires_approval": False},
                    {"order": 2, "name": "Invite to Executive Slack Channel", "type": "slack_invite", "requires_approval": False},
                    {"order": 3, "name": "Add to WhatsApp Platinum Group", "type": "whatsapp_add", "requires_approval": False},
                    {"order": 4, "name": "Send Platinum Welcome Email", "type": "hubspot_email", "requires_approval": True},
                    {"order": 5, "name": "Enroll in Platinum Onboarding", "type": "hubspot_sequence", "requires_approval": False}
                ]
            }
        }
        
        return workflows.get(tier_id, {"error": f"No workflow for tier {tier_id}"})

    @tool(description="Generate a preview of workflow execution")
    def generate_workflow_preview(
        self,
        membership_id: int
    ) -> Dict[str, Any]:
        """Generate a preview of what the workflow will do."""
        return {
            "membership_id": membership_id,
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
            ],
            "message": "Preview generated. Confirm to execute workflow."
        }

    @tool(description="Get workflow execution status")
    def get_execution_status(
        self,
        execution_id: int
    ) -> Dict[str, Any]:
        """Get the status of a workflow execution."""
        return {
            "execution_id": execution_id,
            "status": "completed",
            "completed_steps": 4,
            "total_steps": 4,
            "steps": [
                {"order": 1, "name": "Invite to Slack", "status": "completed"},
                {"order": 2, "name": "Add to WhatsApp", "status": "completed"},
                {"order": 3, "name": "Send Email", "status": "completed"},
                {"order": 4, "name": "Enroll in Sequence", "status": "completed"}
            ]
        }
