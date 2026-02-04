"""
SlackToolkit - Tools for Slack integration with preview/execute modes.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit, tool


class SlackToolkit(Toolkit):
    """
    Tools for Slack integration including channel invites and user management.
    
    Supports both preview mode (validation without execution) and execute mode.
    Used by the SlackIntegrationAgent.
    """

    def __init__(self, tool_config_resolver=None):
        super().__init__(name="slack_toolkit")
        self.resolver = tool_config_resolver
        self.register(self.validate_user)
        self.register(self.invite_to_channel)
        self.register(self.check_user_in_channel)
        self.register(self.get_channel_info)
        self.register(self.list_channels)

    @tool(description="Validate if a user can be invited to Slack workspace")
    def validate_user(
        self,
        project_id: int,
        email: str,
        preview_only: bool = True
    ) -> Dict[str, Any]:
        """
        Validate if a user exists in the Slack workspace or can be invited.
        
        Args:
            project_id: The project's ID (to get Slack config)
            email: User's email address
            preview_only: If True, only validate without taking action
            
        Returns:
            Validation result with user status
        """
        try:
            if self.resolver:
                config = self.resolver.get_slack_config(project_id)
                workspace_domain = config.get("workspace_domain", "unknown")
            else:
                workspace_domain = "mock.slack.com"
            
            # In a real implementation, this would call the Slack API:
            # client = WebClient(token=config["bot_token"])
            # response = client.users_lookupByEmail(email=email)
            
            # Mock response for demonstration
            # Simulate user lookup
            user_exists = email.endswith("@intel.com") or email.endswith("@google.com")
            
            if user_exists:
                return {
                    "valid": True,
                    "status": "found",
                    "message": f"User {email} found in {workspace_domain}",
                    "user_id": f"U{hash(email) % 1000000:06d}",
                    "workspace": workspace_domain,
                    "can_invite": True
                }
            else:
                return {
                    "valid": True,
                    "status": "not_found",
                    "message": f"User {email} not in workspace, will send invite",
                    "workspace": workspace_domain,
                    "can_invite": True,
                    "requires_email_invite": True
                }
                
        except Exception as e:
            return {
                "valid": False,
                "status": "error",
                "message": str(e),
                "can_invite": False
            }

    @tool(description="Invite a user to a Slack channel")
    def invite_to_channel(
        self,
        project_id: int,
        email: str,
        channel_id: str,
        channel_name: Optional[str] = None,
        preview_only: bool = False
    ) -> Dict[str, Any]:
        """
        Invite a user to a Slack channel.
        
        Args:
            project_id: The project's ID (to get Slack config)
            email: User's email address
            channel_id: Target channel ID
            channel_name: Optional channel name for display
            preview_only: If True, only validate without executing
            
        Returns:
            Invitation result or preview
        """
        try:
            if self.resolver:
                config = self.resolver.get_slack_config(project_id)
                workspace_domain = config.get("workspace_domain", "unknown")
            else:
                workspace_domain = "mock.slack.com"
                config = {}
            
            # Validate user first
            user_result = self.validate_user(project_id, email, preview_only=True)
            
            if not user_result.get("can_invite"):
                return {
                    "success": False,
                    "status": "cannot_invite",
                    "message": f"Cannot invite {email}: {user_result.get('message')}",
                    "preview_only": preview_only
                }
            
            if preview_only:
                return {
                    "success": True,
                    "status": "preview",
                    "action": "invite_to_channel",
                    "target": email,
                    "channel_id": channel_id,
                    "channel_name": channel_name or channel_id,
                    "workspace": workspace_domain,
                    "message": f"Would invite {email} to #{channel_name or channel_id}",
                    "user_status": user_result.get("status"),
                    "requires_email_invite": user_result.get("requires_email_invite", False)
                }
            
            # In a real implementation, this would call the Slack API:
            # client = WebClient(token=config["bot_token"])
            # if user_result.get("user_id"):
            #     response = client.conversations_invite(
            #         channel=channel_id,
            #         users=user_result["user_id"]
            #     )
            # else:
            #     # Send email invite
            #     response = client.admin_users_invite(
            #         channel_ids=channel_id,
            #         email=email
            #     )
            
            # Mock successful execution
            return {
                "success": True,
                "status": "invited",
                "action": "invite_to_channel",
                "target": email,
                "channel_id": channel_id,
                "channel_name": channel_name or channel_id,
                "workspace": workspace_domain,
                "message": f"Successfully invited {email} to #{channel_name or channel_id}",
                "executed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "status": "error",
                "error_code": "SLACK_INVITE_ERROR",
                "message": str(e),
                "preview_only": preview_only
            }

    @tool(description="Check if a user is already in a channel")
    def check_user_in_channel(
        self,
        project_id: int,
        user_id: str,
        channel_id: str
    ) -> Dict[str, Any]:
        """
        Check if a user is already a member of a channel.
        
        Args:
            project_id: The project's ID (to get Slack config)
            user_id: Slack user ID
            channel_id: Channel ID to check
            
        Returns:
            Membership status
        """
        try:
            if self.resolver:
                config = self.resolver.get_slack_config(project_id)
            
            # In a real implementation:
            # client = WebClient(token=config["bot_token"])
            # response = client.conversations_members(channel=channel_id)
            # is_member = user_id in response["members"]
            
            # Mock response
            is_member = False  # Assume not a member for new invites
            
            return {
                "user_id": user_id,
                "channel_id": channel_id,
                "is_member": is_member,
                "message": f"User {'is' if is_member else 'is not'} a member of the channel"
            }
            
        except Exception as e:
            return {
                "error": True,
                "message": str(e)
            }

    @tool(description="Get information about a Slack channel")
    def get_channel_info(
        self,
        project_id: int,
        channel_id: str
    ) -> Dict[str, Any]:
        """
        Get information about a Slack channel.
        
        Args:
            project_id: The project's ID (to get Slack config)
            channel_id: Channel ID to query
            
        Returns:
            Channel information
        """
        try:
            if self.resolver:
                config = self.resolver.get_slack_config(project_id)
            
            # In a real implementation:
            # client = WebClient(token=config["bot_token"])
            # response = client.conversations_info(channel=channel_id)
            
            # Mock response
            return {
                "channel_id": channel_id,
                "name": f"channel-{channel_id[-6:]}",
                "is_private": True,
                "member_count": 25,
                "topic": "Membership channel",
                "purpose": "For project members"
            }
            
        except Exception as e:
            return {
                "error": True,
                "message": str(e)
            }

    @tool(description="List available channels in the workspace")
    def list_channels(
        self,
        project_id: int,
        include_private: bool = True,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List available channels in the Slack workspace.
        
        Args:
            project_id: The project's ID (to get Slack config)
            include_private: Include private channels
            limit: Maximum number of channels to return
            
        Returns:
            List of channel information
        """
        try:
            if self.resolver:
                config = self.resolver.get_slack_config(project_id)
            
            # In a real implementation:
            # client = WebClient(token=config["bot_token"])
            # response = client.conversations_list(
            #     types="public_channel,private_channel" if include_private else "public_channel",
            #     limit=limit
            # )
            
            # Mock response
            return [
                {
                    "channel_id": "C0123456789",
                    "name": "pytorch-gold-members",
                    "is_private": True,
                    "member_count": 50
                },
                {
                    "channel_id": "C0123456790",
                    "name": "pytorch-platinum-members",
                    "is_private": True,
                    "member_count": 25
                },
                {
                    "channel_id": "C0123456791",
                    "name": "general",
                    "is_private": False,
                    "member_count": 500
                }
            ]
            
        except Exception as e:
            return []
