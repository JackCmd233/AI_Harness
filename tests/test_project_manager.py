import pytest
import asyncio
from pathlib import Path
from ai_harness.project_manager import ProjectFiles, create_project_files


@pytest.fixture
def temp_projects_dir(tmp_path):
    """Create temporary projects directory"""
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()
    return projects_dir


async def test_create_project_structure(temp_projects_dir: Path):
    """Test creating project file structure"""
    files = ProjectFiles(temp_projects_dir, "test-project")
    await files.create("Build a web app")

    # Check files exist
    assert (files.project_dir).exists()
    assert (files.features_file).exists()
    assert (files.progress_file).exists()


async def test_features_json_structure(temp_projects_dir: Path):
    """Test features.json structure"""
    files = ProjectFiles(temp_projects_dir, "test-project")
    await files.create("Build a web app with login")

    content = files.features_file.read_text()
    assert '"features"' in content or '[' in content
