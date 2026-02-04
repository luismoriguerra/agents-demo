"""
HubSpotToolkit - Tools for HubSpot integration with preview/execute modes.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class HubSpotToolkit(Toolkit):
    """
    Tools for HubSpot integration including contacts, emails, and sequences.
    
    Supports both preview mode (validation without execution) and execute mode.
    Used by the HubSpotIntegrationAgent.
    """

    def __init__(self, tool_config_resolver=None):
        super().__init__(name="hubspot_toolkit")
        self.resolver = tool_config_resolver
        self.register(self.validate_contact)
        self.register(self.create_or_update_contact)
        self.register(self.send_email)
        self.register(self.enroll_in_sequence)
        self.register(self.get_contact)
        self.register(self.get_email_template)
        self.register(self.list_sequences)

    @tool(description="Validate if a contact exists in HubSpot")
    def validate_contact(
        self,
        project_id: int,
        email: str,
        preview_only: bool = True
    ) -> Dict[str, Any]:
        """
        Validate if a contact exists in HubSpot.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            email: Contact's email address
            preview_only: If True, only validate without taking action
            
        Returns:
            Validation result with contact status
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
                portal_id = config.get("portal_id", "unknown")
            else:
                portal_id = "mock_portal"
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # contact = client.crm.contacts.basic_api.get_by_id(
            #     contact_id=email,
            #     id_property="email"
            # )
            
            # Mock response - check if contact "exists"
            contact_exists = True  # Assume contact exists for demo
            
            if contact_exists:
                return {
                    "valid": True,
                    "status": "found",
                    "message": f"Contact {email} found in HubSpot",
                    "contact_id": f"hs_{hash(email) % 10000000}",
                    "portal_id": portal_id,
                    "properties": {
                        "email": email,
                        "firstname": email.split("@")[0].title(),
                        "lastname": "User",
                        "company": email.split("@")[1].split(".")[0].title()
                    }
                }
            else:
                return {
                    "valid": True,
                    "status": "not_found",
                    "message": f"Contact {email} not found, will create",
                    "portal_id": portal_id,
                    "can_create": True
                }
                
        except Exception as e:
            return {
                "valid": False,
                "status": "error",
                "message": str(e)
            }

    @tool(description="Create or update a contact in HubSpot")
    def create_or_update_contact(
        self,
        project_id: int,
        email: str,
        properties: Dict[str, Any],
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Create or update a contact in HubSpot.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            email: Contact's email address
            properties: Contact properties to set
            preview_only: If True, only validate without executing
            
        Returns:
            Create/update result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "create_or_update_contact",
                    "email": email,
                    "properties": properties,
                    "message": f"Would create/update contact {email}"
                }
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # contact = client.crm.contacts.basic_api.create(
            #     SimplePublicObjectInputForCreate(
            #         properties={"email": email, **properties}
            #     )
            # )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "created",
                "action": "create_or_update_contact",
                "email": email,
                "contact_id": f"hs_{hash(email) % 10000000}",
                "properties": properties,
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "HUBSPOT_CONTACT_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Send an email via HubSpot")
    def send_email(
        self,
        project_id: int,
        email: str,
        template_id: str,
        template_name: Optional[str] = None,
        custom_properties: Optional[Dict[str, Any]] = None,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Send an email to a contact using a HubSpot template.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            email: Recipient's email address
            template_id: HubSpot email template ID
            template_name: Optional template name for display
            custom_properties: Optional custom properties for personalization
            preview_only: If True, only validate without executing
            
        Returns:
            Send result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
            else:
                config = {}
            
            # Validate contact first
            contact_result = self.validate_contact(project_id, email, preview_only=True)
            
            if not contact_result.get("valid"):
                return {
                    "success": False,
                    "status": "invalid_contact",
                    "message": contact_result.get("message"),
                    "preview_only": preview_only
                }
            
            # Check for unsubscribe status in a real implementation
            # This would check contact's email subscription status
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "send_email",
                    "target": email,
                    "template_id": template_id,
                    "template_name": template_name or f"Template {template_id}",
                    "contact_status": contact_result.get("status"),
                    "message": f"Would send '{template_name or template_id}' to {email}",
                    "validation": {
                        "contact_exists": contact_result.get("status") == "found",
                        "template_exists": True,  # Would validate in real implementation
                        "can_send": True
                    }
                }
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # email_send = client.marketing.transactional.single_send_api.send_email(
            #     PublicSingleSendRequestEgg(
            #         emailId=template_id,
            #         message=PublicSingleSendEmail(to=email),
            #         customProperties=custom_properties
            #     )
            # )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "sent",
                "action": "send_email",
                "target": email,
                "template_id": template_id,
                "template_name": template_name or f"Template {template_id}",
                "message_id": f"hsm_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "HUBSPOT_EMAIL_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Enroll a contact in a HubSpot sequence")
    def enroll_in_sequence(
        self,
        project_id: int,
        email: str,
        sequence_id: str,
        sequence_name: Optional[str] = None,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Enroll a contact in a HubSpot sequence.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            email: Contact's email address
            sequence_id: HubSpot sequence ID
            sequence_name: Optional sequence name for display
            preview_only: If True, only validate without executing
            
        Returns:
            Enrollment result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
            else:
                config = {}
            
            # Validate contact first
            contact_result = self.validate_contact(project_id, email, preview_only=True)
            
            if not contact_result.get("valid"):
                return {
                    "success": False,
                    "status": "invalid_contact",
                    "message": contact_result.get("message"),
                    "preview_only": preview_only
                }
            
            # Check if already in a sequence
            # This would check in real implementation
            already_in_sequence = False
            current_sequence = None
            
            # Check for warnings
            warnings = []
            if already_in_sequence:
                warnings.append(f"Contact is already in sequence: {current_sequence}")
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "enroll_in_sequence",
                    "target": email,
                    "sequence_id": sequence_id,
                    "sequence_name": sequence_name or f"Sequence {sequence_id}",
                    "contact_status": contact_result.get("status"),
                    "message": f"Would enroll {email} in '{sequence_name or sequence_id}'",
                    "warnings": warnings if warnings else None,
                    "validation": {
                        "contact_exists": contact_result.get("status") == "found",
                        "sequence_exists": True,  # Would validate in real implementation
                        "already_enrolled": already_in_sequence,
                        "can_enroll": True
                    }
                }
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # enrollment = client.automation.sequences_api.enroll(
            #     sequence_id=sequence_id,
            #     contact_id=contact_result["contact_id"]
            # )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "enrolled",
                "action": "enroll_in_sequence",
                "target": email,
                "sequence_id": sequence_id,
                "sequence_name": sequence_name or f"Sequence {sequence_id}",
                "enrollment_id": f"hse_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "HUBSPOT_SEQUENCE_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Get contact details from HubSpot")
    def get_contact(
        self,
        project_id: int,
        email: str
    ) -> Dict[str, Any]:
        """
        Get contact details from HubSpot.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            email: Contact's email address
            
        Returns:
            Contact details
        """
        return self.validate_contact(project_id, email, preview_only=True)

    @tool(description="Get email template details")
    def get_email_template(
        self,
        project_id: int,
        template_id: str
    ) -> Dict[str, Any]:
        """
        Get email template details from HubSpot.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            template_id: Template ID to query
            
        Returns:
            Template information
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # template = client.marketing.transactional.templates_api.get(template_id)
            
            # Mock response
            return {
                "template_id": template_id,
                "name": "Gold Member Welcome",
                "subject": "Welcome to PyTorch Gold Membership!",
                "is_active": True,
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-06-01T00:00:00Z"
            }
            
        except Exception as e:
            return {
                "error": True,
                "message": str(e)
            }

    @tool(description="List available sequences")
    def list_sequences(
        self,
        project_id: int,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List available sequences in HubSpot.
        
        Args:
            project_id: The project's ID (to get HubSpot config)
            limit: Maximum number of sequences to return
            
        Returns:
            List of sequence information
        """
        try:
            if self.resolver:
                config = self.resolver.get_hubspot_config(project_id)
            
            # In a real implementation:
            # client = HubSpot(access_token=config["access_token"])
            # sequences = client.automation.sequences_api.list(limit=limit)
            
            # Mock response
            return [
                {
                    "sequence_id": "87654321",
                    "name": "Gold Onboarding",
                    "is_active": True,
                    "step_count": 5,
                    "enrolled_count": 150
                },
                {
                    "sequence_id": "87654322",
                    "name": "Platinum Onboarding",
                    "is_active": True,
                    "step_count": 8,
                    "enrolled_count": 50
                },
                {
                    "sequence_id": "87654323",
                    "name": "Renewal Reminder",
                    "is_active": True,
                    "step_count": 3,
                    "enrolled_count": 75
                }
            ]
            
        except Exception as e:
            return []
