import pytest
import asyncio
from ai_harness.database import Database, get_db
from ai_harness.models import Project, ProjectStatus


@pytest.fixture
async def db():
    """Create test database"""
    database = Database("sqlite+aiosqlite:///:memory:")
    await database.init()
    yield database
    await database.close()


async def test_create_project(db: Database):
    """Test creating a project"""
    project = Project(
        id="test-1",
        name="Test",
        description="Test project",
        spec="Build something"
    )

    await db.create_project(project)
    result = await db.get_project("test-1")

    assert result is not None
    assert result["name"] == "Test"


async def test_list_projects(db: Database):
    """Test listing projects"""
    project = Project(
        id="test-2",
        name="Test 2",
        description="Test",
        spec="Spec"
    )
    await db.create_project(project)

    projects = await db.list_projects()
    assert len(projects) >= 1
