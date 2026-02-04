"""
WhatsAppToolkit - Tools for WhatsApp Business integration with preview/execute modes.
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class WhatsAppToolkit(Toolkit):
    """
    Tools for WhatsApp Business integration including group management.
    
    Supports both preview mode (validation without execution) and execute mode.
    Used by the WhatsAppIntegrationAgent.
    """

    def __init__(self, tool_config_resolver=None):
        super().__init__(name="whatsapp_toolkit")
        self.resolver = tool_config_resolver
        self.register(self.validate_phone_number)
        self.register(self.add_to_group)
        self.register(self.send_message)
        self.register(self.get_group_info)

    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number to E.164 format."""
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Add + prefix if not present
        if not phone.startswith('+'):
            # Assume US number if 10 digits
            if len(digits) == 10:
                digits = '1' + digits
        
        return '+' + digits

    @tool(description="Validate a phone number for WhatsApp")
    def validate_phone_number(
        self,
        project_id: int,
        phone: str,
        preview_only: bool = True
    ) -> Dict[str, Any]:
        """
        Validate if a phone number is valid and registered on WhatsApp.
        
        Args:
            project_id: The project's ID (to get WhatsApp config)
            phone: Phone number to validate
            preview_only: If True, only validate without taking action
            
        Returns:
            Validation result with phone status
        """
        try:
            if self.resolver:
                config = self.resolver.get_whatsapp_config(project_id)
            
            # Normalize phone number
            normalized = self._normalize_phone(phone)
            
            # Validate format (basic E.164 validation)
            if len(normalized) < 10 or len(normalized) > 15:
                return {
                    "valid": False,
                    "status": "invalid_format",
                    "message": f"Invalid phone number format: {phone}",
                    "normalized": normalized,
                    "can_add": False
                }
            
            # In a real implementation, this would check WhatsApp Business API:
            # Check if the number is registered on WhatsApp
            
            # Mock validation - assume most numbers are valid
            is_whatsapp_user = len(normalized) >= 11
            
            if is_whatsapp_user:
                return {
                    "valid": True,
                    "status": "registered",
                    "message": f"Phone {normalized} is registered on WhatsApp",
                    "normalized": normalized,
                    "can_add": True
                }
            else:
                return {
                    "valid": True,
                    "status": "not_registered",
                    "message": f"Phone {normalized} is not registered on WhatsApp",
                    "normalized": normalized,
                    "can_add": False
                }
                
        except Exception as e:
            return {
                "valid": False,
                "status": "error",
                "message": str(e),
                "can_add": False
            }

    @tool(description="Add a contact to a WhatsApp group")
    def add_to_group(
        self,
        project_id: int,
        phone: str,
        group_id: str,
        group_name: Optional[str] = None,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Add a contact to a WhatsApp group.
        
        Args:
            project_id: The project's ID (to get WhatsApp config)
            phone: Contact's phone number
            group_id: Target group ID
            group_name: Optional group name for display
            preview_only: If True, only validate without executing
            
        Returns:
            Add result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_whatsapp_config(project_id)
            else:
                config = {}
            
            # Validate phone first
            phone_result = self.validate_phone_number(project_id, phone, preview_only=True)
            normalized_phone = phone_result.get("normalized", phone)
            
            if not phone_result.get("can_add"):
                return {
                    "success": False,
                    "status": "cannot_add",
                    "message": f"Cannot add {phone}: {phone_result.get('message')}",
                    "phone_status": phone_result.get("status"),
                    "preview_only": preview_only
                }
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "add_to_group",
                    "target": normalized_phone,
                    "group_id": group_id,
                    "group_name": group_name or group_id,
                    "message": f"Would add {normalized_phone} to {group_name or group_id}",
                    "phone_status": phone_result.get("status")
                }
            
            # In a real implementation, this would call WhatsApp Business API:
            # response = whatsapp_client.groups.add_participant(
            #     group_id=group_id,
            #     phone=normalized_phone
            # )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "added",
                "action": "add_to_group",
                "target": normalized_phone,
                "group_id": group_id,
                "group_name": group_name or group_id,
                "message": f"Successfully added {normalized_phone} to {group_name or group_id}",
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "WHATSAPP_ADD_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Send a WhatsApp message to a contact")
    def send_message(
        self,
        project_id: int,
        phone: str,
        message: str,
        template_name: Optional[str] = None,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp message to a contact.
        
        Args:
            project_id: The project's ID (to get WhatsApp config)
            phone: Recipient's phone number
            message: Message text (or template parameters if using template)
            template_name: Optional template name for approved templates
            preview_only: If True, only validate without executing
            
        Returns:
            Send result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_whatsapp_config(project_id)
            
            # Validate phone
            phone_result = self.validate_phone_number(project_id, phone, preview_only=True)
            normalized_phone = phone_result.get("normalized", phone)
            
            if not phone_result.get("valid"):
                return {
                    "success": False,
                    "status": "invalid_phone",
                    "message": phone_result.get("message"),
                    "preview_only": preview_only
                }
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "send_message",
                    "target": normalized_phone,
                    "template": template_name,
                    "message_preview": message[:100] + "..." if len(message) > 100 else message,
                    "phone_status": phone_result.get("status")
                }
            
            # In a real implementation:
            # if template_name:
            #     response = whatsapp_client.messages.send_template(
            #         to=normalized_phone,
            #         template=template_name,
            #         parameters=message
            #     )
            # else:
            #     response = whatsapp_client.messages.send_text(
            #         to=normalized_phone,
            #         text=message
            #     )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "sent",
                "action": "send_message",
                "target": normalized_phone,
                "message_id": f"wam_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "WHATSAPP_SEND_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Get information about a WhatsApp group")
    def get_group_info(
        self,
        project_id: int,
        group_id: str
    ) -> Dict[str, Any]:
        """
        Get information about a WhatsApp group.
        
        Args:
            project_id: The project's ID (to get WhatsApp config)
            group_id: Group ID to query
            
        Returns:
            Group information
        """
        try:
            if self.resolver:
                config = self.resolver.get_whatsapp_config(project_id)
            
            # In a real implementation:
            # response = whatsapp_client.groups.get_info(group_id)
            
            # Mock response
            return {
                "group_id": group_id,
                "name": f"PyTorch Partners",
                "description": "Partner group for PyTorch membership",
                "participant_count": 45,
                "max_participants": 256,
                "can_add_participants": True,
                "created_at": "2025-01-01T00:00:00Z"
            }
            
        except Exception as e:
            return {
                "error": True,
                "message": str(e)
            }
