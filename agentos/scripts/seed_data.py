"""
Seed Data Script - Creates sample data for the Membership Workflow System.

This script creates:
- PyTorch project with tool configurations
- Gold and Platinum membership tiers
- Workflow definitions with steps
- Sample company (Intel) with contacts

Usage:
    python -m scripts.seed_data
    
Or from the agentos directory:
    python scripts/seed_data.py
"""

import sys
import os
from datetime import datetime, date, timedelta
from decimal import Decimal

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import (
    Base, Project, Company, Contact, MembershipTier, 
    ProjectToolConfig, CompanyMembership, WorkflowDefinition, WorkflowStep
)


def create_seed_data(db_url: str = "postgresql+psycopg://ai:ai@localhost:5532/ai"):
    """Create seed data for the membership workflow system."""
    
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        print("Creating seed data...")
        
        # ====================================================================
        # 1. Create PyTorch Project
        # ====================================================================
        print("\n1. Creating PyTorch project...")
        
        pytorch = db.query(Project).filter(Project.name == "PyTorch").first()
        if not pytorch:
            pytorch = Project(
                name="PyTorch",
                description="PyTorch is an open source machine learning framework based on the Torch library.",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(pytorch)
            db.commit()
            db.refresh(pytorch)
            print(f"   Created project: PyTorch (ID: {pytorch.id})")
        else:
            print(f"   Project already exists: PyTorch (ID: {pytorch.id})")
        
        # ====================================================================
        # 2. Create Tool Configurations for PyTorch
        # ====================================================================
        print("\n2. Creating tool configurations...")
        
        # Slack config
        slack_config = db.query(ProjectToolConfig).filter(
            ProjectToolConfig.project_id == pytorch.id,
            ProjectToolConfig.tool_type == "slack"
        ).first()
        
        if not slack_config:
            slack_config = ProjectToolConfig(
                project_id=pytorch.id,
                tool_type="slack",
                is_enabled=True,
                config={
                    "workspace_id": "T0123PYTORCH",
                    "workspace_name": "PyTorch Foundation",
                    "workspace_domain": "pytorch.slack.com",
                    "bot_token_secret": "PYTORCH_SLACK_BOT_TOKEN",
                    "default_channel_id": "C0123456789",
                    "admin_user_ids": ["U001ADMIN", "U002ADMIN"]
                },
                validation_status="valid",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(slack_config)
            print("   Created Slack config for PyTorch")
        
        # WhatsApp config
        whatsapp_config = db.query(ProjectToolConfig).filter(
            ProjectToolConfig.project_id == pytorch.id,
            ProjectToolConfig.tool_type == "whatsapp"
        ).first()
        
        if not whatsapp_config:
            whatsapp_config = ProjectToolConfig(
                project_id=pytorch.id,
                tool_type="whatsapp",
                is_enabled=True,
                config={
                    "business_account_id": "1234567890",
                    "phone_number_id": "0987654321",
                    "access_token_secret": "PYTORCH_WHATSAPP_TOKEN",
                    "default_group_id": "123456789@g.us",
                    "webhook_verify_token_secret": "PYTORCH_WA_VERIFY_TOKEN"
                },
                validation_status="valid",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(whatsapp_config)
            print("   Created WhatsApp config for PyTorch")
        
        # HubSpot config
        hubspot_config = db.query(ProjectToolConfig).filter(
            ProjectToolConfig.project_id == pytorch.id,
            ProjectToolConfig.tool_type == "hubspot"
        ).first()
        
        if not hubspot_config:
            hubspot_config = ProjectToolConfig(
                project_id=pytorch.id,
                tool_type="hubspot",
                is_enabled=True,
                config={
                    "portal_id": "12345678",
                    "portal_name": "PyTorch Foundation",
                    "access_token_secret": "PYTORCH_HUBSPOT_TOKEN",
                    "default_owner_id": "123456",
                    "welcome_email_template_id": "12345",
                    "onboarding_sequence_id": "67890"
                },
                validation_status="valid",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(hubspot_config)
            print("   Created HubSpot config for PyTorch")
        
        db.commit()
        
        # ====================================================================
        # 3. Create Membership Tiers
        # ====================================================================
        print("\n3. Creating membership tiers...")
        
        # Gold tier
        gold_tier = db.query(MembershipTier).filter(
            MembershipTier.project_id == pytorch.id,
            MembershipTier.name == "Gold"
        ).first()
        
        if not gold_tier:
            gold_tier = MembershipTier(
                project_id=pytorch.id,
                name="Gold",
                level=2,
                price_annual=Decimal("50000.00"),
                features={
                    "slack_private_channel": True,
                    "whatsapp_group": True,
                    "hubspot_welcome_sequence": True,
                    "quarterly_reviews": True,
                    "priority_support": True,
                    "early_access": False
                },
                created_at=datetime.utcnow()
            )
            db.add(gold_tier)
            db.commit()
            db.refresh(gold_tier)
            print(f"   Created Gold tier (ID: {gold_tier.id})")
        else:
            print(f"   Gold tier already exists (ID: {gold_tier.id})")
        
        # Platinum tier
        platinum_tier = db.query(MembershipTier).filter(
            MembershipTier.project_id == pytorch.id,
            MembershipTier.name == "Platinum"
        ).first()
        
        if not platinum_tier:
            platinum_tier = MembershipTier(
                project_id=pytorch.id,
                name="Platinum",
                level=3,
                price_annual=Decimal("100000.00"),
                features={
                    "slack_private_channel": True,
                    "whatsapp_group": True,
                    "hubspot_welcome_sequence": True,
                    "quarterly_reviews": True,
                    "priority_support": True,
                    "early_access": True,
                    "dedicated_support": True,
                    "custom_integrations": True
                },
                created_at=datetime.utcnow()
            )
            db.add(platinum_tier)
            db.commit()
            db.refresh(platinum_tier)
            print(f"   Created Platinum tier (ID: {platinum_tier.id})")
        else:
            print(f"   Platinum tier already exists (ID: {platinum_tier.id})")
        
        # ====================================================================
        # 4. Create Workflow Definitions
        # ====================================================================
        print("\n4. Creating workflow definitions...")
        
        # Gold tier workflow
        gold_workflow = db.query(WorkflowDefinition).filter(
            WorkflowDefinition.tier_id == gold_tier.id,
            WorkflowDefinition.name == "Gold Member Onboarding"
        ).first()
        
        if not gold_workflow:
            gold_workflow = WorkflowDefinition(
                tier_id=gold_tier.id,
                name="Gold Member Onboarding",
                description="Onboarding workflow for Gold tier members",
                is_active=True,
                created_at=datetime.utcnow()
            )
            db.add(gold_workflow)
            db.commit()
            db.refresh(gold_workflow)
            print(f"   Created Gold workflow (ID: {gold_workflow.id})")
            
            # Create workflow steps for Gold tier
            gold_steps = [
                WorkflowStep(
                    workflow_id=gold_workflow.id,
                    name="Invite to Private Slack Channel",
                    step_type="slack_invite",
                    order=1,
                    config={
                        "channel_id": "C0123456789",
                        "channel_name": "pytorch-gold-members",
                        "contact_roles": ["primary", "technical"]
                    },
                    is_required=True,
                    max_retries=5,
                    retry_delay_seconds=60,
                    requires_approval=False,
                    approval_type="none",
                    on_failure="retry",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=gold_workflow.id,
                    name="Add to WhatsApp Partner Group",
                    step_type="whatsapp_add",
                    order=2,
                    config={
                        "group_id": "123456789@g.us",
                        "group_name": "PyTorch Gold Partners",
                        "contact_roles": ["primary"]
                    },
                    is_required=False,
                    max_retries=2,
                    retry_delay_seconds=30,
                    requires_approval=False,
                    approval_type="none",
                    on_failure="skip",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=gold_workflow.id,
                    name="Send Welcome Email via HubSpot",
                    step_type="hubspot_email",
                    order=3,
                    config={
                        "template_id": "12345678",
                        "template_name": "Gold Member Welcome",
                        "contact_roles": ["primary", "technical", "billing"]
                    },
                    is_required=True,
                    max_retries=3,
                    retry_delay_seconds=60,
                    requires_approval=True,
                    approval_type="always",
                    approval_roles=["admin", "marketing_manager"],
                    approval_timeout_hours=24,
                    on_failure="pause",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=gold_workflow.id,
                    name="Enroll in HubSpot Onboarding Sequence",
                    step_type="hubspot_sequence",
                    order=4,
                    config={
                        "sequence_id": "87654321",
                        "sequence_name": "Gold Onboarding",
                        "contact_roles": ["primary"]
                    },
                    is_required=True,
                    max_retries=3,
                    retry_delay_seconds=60,
                    requires_approval=True,
                    approval_type="on_warning",
                    approval_roles=["admin"],
                    on_failure="pause",
                    created_at=datetime.utcnow()
                )
            ]
            
            for step in gold_steps:
                db.add(step)
            db.commit()
            print(f"   Created {len(gold_steps)} steps for Gold workflow")
        else:
            print(f"   Gold workflow already exists (ID: {gold_workflow.id})")
        
        # Platinum tier workflow
        platinum_workflow = db.query(WorkflowDefinition).filter(
            WorkflowDefinition.tier_id == platinum_tier.id,
            WorkflowDefinition.name == "Platinum Member Onboarding"
        ).first()
        
        if not platinum_workflow:
            platinum_workflow = WorkflowDefinition(
                tier_id=platinum_tier.id,
                name="Platinum Member Onboarding",
                description="Premium onboarding workflow for Platinum tier members",
                is_active=True,
                created_at=datetime.utcnow()
            )
            db.add(platinum_workflow)
            db.commit()
            db.refresh(platinum_workflow)
            print(f"   Created Platinum workflow (ID: {platinum_workflow.id})")
            
            # Create workflow steps for Platinum tier
            platinum_steps = [
                WorkflowStep(
                    workflow_id=platinum_workflow.id,
                    name="Invite to Platinum Slack Channel",
                    step_type="slack_invite",
                    order=1,
                    config={
                        "channel_id": "C0987654321",
                        "channel_name": "pytorch-platinum-members",
                        "contact_roles": ["primary", "technical"]
                    },
                    is_required=True,
                    max_retries=5,
                    retry_delay_seconds=60,
                    requires_approval=False,
                    on_failure="retry",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=platinum_workflow.id,
                    name="Invite to Executive Slack Channel",
                    step_type="slack_invite",
                    order=2,
                    config={
                        "channel_id": "C0111222333",
                        "channel_name": "pytorch-executive",
                        "contact_roles": ["primary"]
                    },
                    is_required=True,
                    max_retries=5,
                    retry_delay_seconds=60,
                    requires_approval=False,
                    on_failure="retry",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=platinum_workflow.id,
                    name="Add to WhatsApp Platinum Group",
                    step_type="whatsapp_add",
                    order=3,
                    config={
                        "group_id": "987654321@g.us",
                        "group_name": "PyTorch Platinum Partners",
                        "contact_roles": ["primary"]
                    },
                    is_required=True,
                    max_retries=3,
                    retry_delay_seconds=30,
                    requires_approval=False,
                    on_failure="pause",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=platinum_workflow.id,
                    name="Send Platinum Welcome Email",
                    step_type="hubspot_email",
                    order=4,
                    config={
                        "template_id": "99999999",
                        "template_name": "Platinum Member Welcome",
                        "contact_roles": ["primary", "technical", "billing"]
                    },
                    is_required=True,
                    max_retries=3,
                    requires_approval=True,
                    approval_type="always",
                    approval_roles=["admin"],
                    approval_timeout_hours=12,
                    on_failure="pause",
                    created_at=datetime.utcnow()
                ),
                WorkflowStep(
                    workflow_id=platinum_workflow.id,
                    name="Enroll in Platinum Onboarding Sequence",
                    step_type="hubspot_sequence",
                    order=5,
                    config={
                        "sequence_id": "11111111",
                        "sequence_name": "Platinum Onboarding",
                        "contact_roles": ["primary"]
                    },
                    is_required=True,
                    max_retries=3,
                    requires_approval=True,
                    approval_type="on_warning",
                    approval_roles=["admin"],
                    on_failure="pause",
                    created_at=datetime.utcnow()
                )
            ]
            
            for step in platinum_steps:
                db.add(step)
            db.commit()
            print(f"   Created {len(platinum_steps)} steps for Platinum workflow")
        else:
            print(f"   Platinum workflow already exists (ID: {platinum_workflow.id})")
        
        # ====================================================================
        # 5. Create Sample Company (Intel)
        # ====================================================================
        print("\n5. Creating sample company (Intel)...")
        
        intel = db.query(Company).filter(Company.name == "Intel").first()
        if not intel:
            intel = Company(
                name="Intel",
                domain="intel.com",
                logo_url="https://upload.wikimedia.org/wikipedia/commons/7/7d/Intel_logo_%282006-2020%29.svg",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            db.add(intel)
            db.commit()
            db.refresh(intel)
            print(f"   Created company: Intel (ID: {intel.id})")
            
            # Create contacts for Intel
            contacts = [
                Contact(
                    company_id=intel.id,
                    name="John Smith",
                    email="john.smith@intel.com",
                    phone="+1-555-123-4567",
                    role="primary",
                    created_at=datetime.utcnow()
                ),
                Contact(
                    company_id=intel.id,
                    name="Jane Doe",
                    email="jane.doe@intel.com",
                    phone="+1-555-234-5678",
                    role="technical",
                    created_at=datetime.utcnow()
                ),
                Contact(
                    company_id=intel.id,
                    name="Bob Johnson",
                    email="bob.johnson@intel.com",
                    role="billing",
                    created_at=datetime.utcnow()
                )
            ]
            
            for contact in contacts:
                db.add(contact)
            db.commit()
            print(f"   Created {len(contacts)} contacts for Intel")
        else:
            print(f"   Company Intel already exists (ID: {intel.id})")
        
        # ====================================================================
        # 6. Create Sample Membership
        # ====================================================================
        print("\n6. Creating sample membership...")
        
        intel_membership = db.query(CompanyMembership).filter(
            CompanyMembership.company_id == intel.id,
            CompanyMembership.project_id == pytorch.id
        ).first()
        
        if not intel_membership:
            intel_membership = CompanyMembership(
                company_id=intel.id,
                project_id=pytorch.id,
                tier_id=gold_tier.id,
                status="pending",
                start_date=date.today(),
                end_date=date.today() + timedelta(days=365),
                created_at=datetime.utcnow()
            )
            db.add(intel_membership)
            db.commit()
            db.refresh(intel_membership)
            print(f"   Created membership for Intel -> PyTorch Gold (ID: {intel_membership.id})")
        else:
            print(f"   Membership already exists (ID: {intel_membership.id})")
        
        # ====================================================================
        # Summary
        # ====================================================================
        print("\n" + "="*60)
        print("SEED DATA CREATED SUCCESSFULLY")
        print("="*60)
        print(f"\nProject: {pytorch.name} (ID: {pytorch.id})")
        print(f"\nTiers:")
        print(f"  - Gold (ID: {gold_tier.id}): ${gold_tier.price_annual}/year")
        print(f"  - Platinum (ID: {platinum_tier.id}): ${platinum_tier.price_annual}/year")
        print(f"\nWorkflows:")
        print(f"  - Gold Member Onboarding: {len(gold_workflow.steps)} steps")
        print(f"  - Platinum Member Onboarding: {len(platinum_workflow.steps)} steps")
        print(f"\nSample Company:")
        print(f"  - Intel (ID: {intel.id}) with {len(intel.contacts)} contacts")
        print(f"\nSample Membership:")
        print(f"  - Intel -> PyTorch Gold (ID: {intel_membership.id})")
        print(f"\nTool Configurations:")
        print(f"  - Slack: {slack_config.config.get('workspace_domain')}")
        print(f"  - WhatsApp: Enabled")
        print(f"  - HubSpot: Portal {hubspot_config.config.get('portal_id')}")
        print("\n" + "="*60)
        
        return {
            "project": pytorch,
            "tiers": [gold_tier, platinum_tier],
            "workflows": [gold_workflow, platinum_workflow],
            "company": intel,
            "membership": intel_membership
        }
        
    except Exception as e:
        db.rollback()
        print(f"\nError creating seed data: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Create seed data for the Membership Workflow System")
    parser.add_argument(
        "--db-url",
        default="postgresql+psycopg://ai:ai@localhost:5532/ai",
        help="Database URL"
    )
    args = parser.parse_args()
    
    create_seed_data(args.db_url)
