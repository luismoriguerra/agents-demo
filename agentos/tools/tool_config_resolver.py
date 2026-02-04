"""
ToolConfigResolver - Resolves project-specific tool configurations at runtime.
"""

import os
from typing import Any, Dict, Optional


class ToolNotConfiguredError(Exception):
    """Raised when a tool is not configured for a project."""
    pass


class ToolConfigResolver:
    """
    Resolves tool configurations for a specific project.
    
    Fetches project-specific tool configurations from the database and resolves
    secret references to actual values using a secrets manager.
    """

    def __init__(self, db_session, secrets_manager=None):
        """
        Initialize the resolver.
        
        Args:
            db_session: SQLAlchemy database session
            secrets_manager: Optional secrets manager for resolving secret references.
                           If not provided, falls back to environment variables.
        """
        self.db = db_session
        self.secrets = secrets_manager

    def get_tool_config(self, project_id: int, tool_type: str) -> Dict[str, Any]:
        """
        Retrieve the tool configuration for a project.
        
        Resolves secret references to actual values.
        
        Args:
            project_id: The project's ID
            tool_type: The tool type (slack, whatsapp, hubspot)
            
        Returns:
            Resolved configuration dictionary
            
        Raises:
            ToolNotConfiguredError: If the tool is not configured for the project
        """
        from models import ProjectToolConfig
        
        config = self.db.query(ProjectToolConfig).filter(
            ProjectToolConfig.project_id == project_id,
            ProjectToolConfig.tool_type == tool_type,
            ProjectToolConfig.is_enabled == True
        ).first()
        
        if not config:
            raise ToolNotConfiguredError(
                f"Tool '{tool_type}' is not configured or enabled for project {project_id}"
            )
        
        # Resolve secrets in the config
        resolved_config = self._resolve_secrets(config.config)
        resolved_config["_project_id"] = project_id
        resolved_config["_tool_type"] = tool_type
        resolved_config["_config_id"] = config.id
        
        return resolved_config

    def _resolve_secrets(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve secret references in a configuration dictionary.
        
        Looks for keys ending in '_secret' and replaces them with resolved values.
        
        Args:
            config: Configuration dictionary with potential secret references
            
        Returns:
            Configuration with secrets resolved
        """
        resolved = {}
        
        for key, value in config.items():
            if key.endswith("_secret"):
                # This is a secret reference - resolve it
                actual_key = key[:-7]  # Remove '_secret' suffix
                secret_value = self._get_secret(value)
                if secret_value:
                    resolved[actual_key] = secret_value
                else:
                    # Keep the reference if we can't resolve it (for debugging)
                    resolved[key] = value
            elif isinstance(value, dict):
                # Recursively resolve nested dicts
                resolved[key] = self._resolve_secrets(value)
            else:
                resolved[key] = value
        
        return resolved

    def _get_secret(self, secret_name: str) -> Optional[str]:
        """
        Get a secret value from the secrets manager or environment.
        
        Args:
            secret_name: Name of the secret to retrieve
            
        Returns:
            The secret value or None if not found
        """
        if self.secrets:
            # Use the provided secrets manager
            try:
                return self.secrets.get_secret(secret_name)
            except Exception:
                pass
        
        # Fall back to environment variables
        return os.environ.get(secret_name)

    def get_slack_config(self, project_id: int) -> Dict[str, Any]:
        """
        Get Slack configuration for a project.
        
        Args:
            project_id: The project's ID
            
        Returns:
            Slack configuration with bot_token resolved
        """
        return self.get_tool_config(project_id, "slack")

    def get_hubspot_config(self, project_id: int) -> Dict[str, Any]:
        """
        Get HubSpot configuration for a project.
        
        Args:
            project_id: The project's ID
            
        Returns:
            HubSpot configuration with access_token resolved
        """
        return self.get_tool_config(project_id, "hubspot")

    def get_whatsapp_config(self, project_id: int) -> Dict[str, Any]:
        """
        Get WhatsApp configuration for a project.
        
        Args:
            project_id: The project's ID
            
        Returns:
            WhatsApp configuration with access_token resolved
        """
        return self.get_tool_config(project_id, "whatsapp")

    def validate_tool_config(self, project_id: int, tool_type: str) -> Dict[str, Any]:
        """
        Validate a tool configuration without executing any actions.
        
        Args:
            project_id: The project's ID
            tool_type: The tool type to validate
            
        Returns:
            Validation result with status and any issues
        """
        from datetime import datetime
        from models import ProjectToolConfig
        
        try:
            config = self.get_tool_config(project_id, tool_type)
            
            # Check for required fields based on tool type
            required_fields = {
                "slack": ["workspace_id", "bot_token"],
                "hubspot": ["portal_id", "access_token"],
                "whatsapp": ["business_account_id", "access_token"]
            }
            
            missing_fields = []
            for field in required_fields.get(tool_type, []):
                if field not in config or not config[field]:
                    missing_fields.append(field)
            
            if missing_fields:
                return {
                    "valid": False,
                    "status": "invalid",
                    "message": f"Missing required fields: {', '.join(missing_fields)}"
                }
            
            # Update validation status in DB
            db_config = self.db.query(ProjectToolConfig).filter(
                ProjectToolConfig.id == config["_config_id"]
            ).first()
            
            if db_config:
                db_config.last_validated_at = datetime.utcnow()
                db_config.validation_status = "valid"
                db_config.validation_error = None
                self.db.commit()
            
            return {
                "valid": True,
                "status": "valid",
                "message": "Configuration is valid"
            }
            
        except ToolNotConfiguredError as e:
            return {
                "valid": False,
                "status": "not_configured",
                "message": str(e)
            }
        except Exception as e:
            return {
                "valid": False,
                "status": "error",
                "message": f"Validation error: {str(e)}"
            }

    def list_configured_tools(self, project_id: int) -> list:
        """
        List all configured tools for a project.
        
        Args:
            project_id: The project's ID
            
        Returns:
            List of configured tool types with their status
        """
        from models import ProjectToolConfig
        
        configs = self.db.query(ProjectToolConfig).filter(
            ProjectToolConfig.project_id == project_id
        ).all()
        
        return [
            {
                "tool_type": c.tool_type,
                "is_enabled": c.is_enabled,
                "validation_status": c.validation_status,
                "last_validated_at": c.last_validated_at.isoformat() if c.last_validated_at else None
            }
            for c in configs
        ]
