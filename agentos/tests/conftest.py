"""
Pytest configuration and fixtures for Scenario testing.

This module provides:
- Scenario framework configuration
- Helper fixtures for test data
"""

import os
import sys
import pytest
import scenario

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# ============================================================================
# Scenario Framework Configuration
# ============================================================================

def pytest_configure(config):
    """Configure Scenario defaults at test session start."""
    # Use a faster/cheaper model for user simulation and judging
    scenario.configure(default_model="openai/gpt-4o-mini")


# ============================================================================
# Helper Fixtures
# ============================================================================

@pytest.fixture
def sample_company_data():
    """Sample company data for testing."""
    return {
        "name": "Intel",
        "domain": "intel.com",
        "contacts": [
            {"name": "John Smith", "email": "john.smith@intel.com", "role": "primary"},
            {"name": "Jane Doe", "email": "jane.doe@intel.com", "role": "technical"},
        ]
    }


@pytest.fixture
def sample_project_data():
    """Sample project data for testing."""
    return {
        "name": "PyTorch",
        "tiers": ["Gold", "Platinum"]
    }
