import pytest
from ai_harness.mcp_server import create_project_tool, list_projects_tool


def test_create_project_tool_signature():
    """Test create_project tool has correct signature"""
    # Tool exports are string identifiers
    assert create_project_tool == "create_project"
    assert list_projects_tool == "list_projects"
