import pytest
from datetime import datetime
from ai_harness.models import Project, ProjectStatus


def test_project_status_enum():
    """Test ProjectStatus enum values"""
    assert ProjectStatus.CREATED == "created"
    assert ProjectStatus.RUNNING == "running"
    assert ProjectStatus.PAUSED == "paused"
    assert ProjectStatus.COMPLETED == "completed"
    assert ProjectStatus.FAILED == "failed"


def test_project_creation():
    """Test Project model creation"""
    project = Project(
        id="test-123",
        name="Test Project",
        description="A test project",
        spec="Build a simple web app"
    )

    assert project.id == "test-123"
    assert project.name == "Test Project"
    assert project.status == ProjectStatus.CREATED
    assert project.progress == 0.0
