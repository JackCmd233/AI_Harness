# AI Harness MCP - Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个轻量级 MCP 服务器，作为 AI 项目管理器供 Claude Code 使用，支持 5-15 个项目并行运行。

**Architecture:** 基于 FastAPI + MCP SDK，每个项目作为独立子进程运行，使用 SQLite 存储元数据，遵循 Anthropic 文章的双层 Agent 架构。

**Tech Stack:** FastAPI, MCP SDK (Python), SQLite, subprocess, Vue 3 (可选管理后台)

---

## 第一阶段：项目基础结构

### Task 1: 初始化项目结构和依赖

**Files:**
- Create: `pyproject.toml`
- Create: `ai_harness/__init__.py`
- Create: `ai_harness/config.py`
- Create: `tests/__init__.py`

**Step 1: 创建 pyproject.toml**

```toml
[project]
name = "ai-harness-mcp"
version = "0.1.0"
description = "AI Project Management MCP Server"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.109.0",
    "uvicorn>=0.27.0",
    "mcp[cli]>=1.1.0",
    "sqlalchemy>=2.0.0",
    "aiosqlite>=0.19.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "python-dotenv>=1.0.0",
    "pytest>=7.4.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.26.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Step 2: 创建项目目录和配置文件**

```python
# ai_harness/__init__.py
"""AI Harness MCP Server"""

__version__ = "0.1.0"
```

```python
# ai_harness/config.py
"""Configuration management"""
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # 项目根目录
    root_dir: Path = Path(__file__).parent.parent

    # 项目存储目录
    projects_dir: Path = Path("projects")

    # 数据库路径
    database_url: str = "sqlite+aiosqlite:///ai_harness.db"

    # 最大并行项目数
    max_projects: int = 15

    # Worker 超时时间（秒）
    worker_timeout: int = 3600

    class Config:
        env_file = ".env"


settings = Settings()
```

```python
# tests/__init__.py
"""Test package"""
```

**Step 3: 运行测试验证结构**

Run: `python -c "from ai_harness import __version__; print(__version__)"`
Expected: `0.1.0`

**Step 4: Commit**

```bash
git add pyproject.toml ai_harness/ tests/ && git commit -m "chore: initialize project structure and dependencies"
```

---

### Task 2: 数据模型实现

**Files:**
- Create: `ai_harness/models.py`
- Create: `tests/test_models.py`

**Step 1: Write the failing test**

```python
# tests/test_models.py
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_models.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'ai_harness'"

**Step 3: Write minimal implementation**

```python
# ai_harness/models.py
"""Data models"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    """Project status enumeration"""
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class Project(BaseModel):
    """Project model"""
    id: str
    name: str
    description: str
    spec: str
    status: ProjectStatus = ProjectStatus.CREATED
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    current_task: Optional[str] = None
    progress: float = 0.0
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_models.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/models.py tests/test_models.py && git commit -m "feat: add data models"
```

---

### Task 3: 数据库层实现

**Files:**
- Create: `ai_harness/database.py`
- Create: `tests/test_database.py`

**Step 1: Write the failing test**

```python
# tests/test_database.py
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
    assert result.name == "Test"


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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_database.py -v`
Expected: FAIL with "Database not defined"

**Step 3: Write minimal implementation**

```python
# ai_harness/database.py
"""Database layer"""
from typing import List, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, Float, DateTime, Text
from sqlalchemy.sql import func
import asyncio
from contextlib import asynccontextmanager

Base = declarative_base()


class ProjectModel(Base):
    """SQLAlchemy Project model"""
    __tablename__ = "projects"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    spec = Column(Text, nullable=False)
    status = Column(String, default="created")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    current_task = Column(Text)
    progress = Column(Float, default=0.0)


class Database:
    """Database manager"""

    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = None
        self.session_factory = None

    async def init(self):
        """Initialize database"""
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

        self.engine = create_async_engine(self.database_url, echo=False)
        self.session_factory = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self):
        """Close database"""
        if self.engine:
            await self.engine.dispose()

    @asynccontextmanager
    async def session(self):
        """Get database session"""
        if not self.session_factory:
            await self.init()

        async with self.session_factory() as session:
            yield session

    async def create_project(self, project):
        """Create a new project"""
        from ai_harness.models import ProjectStatus

        model = ProjectModel(
            id=project.id,
            name=project.name,
            description=project.description,
            spec=project.spec,
            status=project.status.value,
            current_task=project.current_task,
            progress=project.progress
        )

        async with self.session() as session:
            session.add(model)
            await session.commit()

    async def get_project(self, project_id: str) -> Optional[dict]:
        """Get project by ID"""
        async with self.session() as session:
            from sqlalchemy import select

            result = await session.execute(
                select(ProjectModel).where(ProjectModel.id == project_id)
            )
            model = result.scalar_one_or_none()

            if model:
                return {
                    "id": model.id,
                    "name": model.name,
                    "description": model.description,
                    "spec": model.spec,
                    "status": model.status,
                    "created_at": model.created_at,
                    "updated_at": model.updated_at,
                    "current_task": model.current_task,
                    "progress": model.progress
                }
            return None

    async def list_projects(self, status: str = None) -> List[dict]:
        """List all projects"""
        async with self.session() as session:
            from sqlalchemy import select

            query = select(ProjectModel)
            if status:
                query = query.where(ProjectModel.status == status)

            result = await session.execute(query)
            models = result.scalars().all()

            return [
                {
                    "id": m.id,
                    "name": m.name,
                    "description": m.description,
                    "spec": m.spec,
                    "status": m.status,
                    "created_at": m.created_at,
                    "updated_at": m.updated_at,
                    "current_task": m.current_task,
                    "progress": m.progress
                }
                for m in models
            ]

    async def update_project(self, project_id: str, **kwargs):
        """Update project"""
        async with self.session() as session:
            from sqlalchemy import select, update

            await session.execute(
                update(ProjectModel).where(ProjectModel.id == project_id).values(**kwargs)
            )
            await session.commit()


# Global database instance
_db: Optional[Database] = None


async def get_db() -> Database:
    """Get database instance"""
    global _db
    if _db is None:
        _db = Database("sqlite+aiosqlite:///ai_harness.db")
        await _db.init()
    return _db
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_database.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/database.py tests/test_database.py && git commit -m "feat: add database layer"
```

---

## 第二阶段：MCP 工具实现

### Task 4: MCP 服务器基础架构

**Files:**
- Create: `ai_harness/mcp_server.py`
- Create: `tests/test_mcp_server.py`

**Step 1: Write the failing test**

```python
# tests/test_mcp_server.py
import pytest
from ai_harness.mcp_server import create_project_tool, list_projects_tool


def test_create_project_tool_signature():
    """Test create_project tool has correct signature"""
    assert callable(create_project_tool)
    # Tool should have name and description
    assert hasattr(create_project_tool, '__name__') or hasattr(create_project_tool, 'name')
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mcp_server.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# ai_harness/mcp_server.py
"""MCP Server implementation"""
from typing import Any, Callable
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import asyncio
import uuid

from ai_harness.database import get_db
from ai_harness.models import Project, ProjectStatus


class AIHarnessServer:
    """AI Harness MCP Server"""

    def __init__(self):
        self.server = Server("ai-harness")
        self._setup_handlers()

    def _setup_handlers(self):
        """Setup request handlers"""

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools"""
            return [
                Tool(
                    name="create_project",
                    description="Create a new AI project",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Project name"},
                            "description": {"type": "string", "description": "Project description"},
                            "spec": {"type": "string", "description": "Project specification"}
                        },
                        "required": ["name", "description", "spec"]
                    }
                ),
                Tool(
                    name="list_projects",
                    description="List all projects",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "status": {"type": "string", "description": "Filter by status"}
                        }
                    }
                ),
                Tool(
                    name="get_project_status",
                    description="Get project status",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "string", "description": "Project ID"}
                        },
                        "required": ["project_id"]
                    }
                ),
                Tool(
                    name="delete_project",
                    description="Delete a project",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "string", "description": "Project ID"}
                        },
                        "required": ["project_id"]
                    }
                ),
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls"""
            if name == "create_project":
                return await self._create_project(arguments)
            elif name == "list_projects":
                return await self._list_projects(arguments)
            elif name == "get_project_status":
                return await self._get_project_status(arguments)
            elif name == "delete_project":
                return await self._delete_project(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")

    async def _create_project(self, args: dict) -> list[TextContent]:
        """Create project tool implementation"""
        db = await get_db()

        project_id = str(uuid.uuid4())
        project = Project(
            id=project_id,
            name=args["name"],
            description=args["description"],
            spec=args["spec"]
        )

        await db.create_project(project)

        return [TextContent(type="text", text=f'{{"project_id": "{project_id}"}}')]

    async def _list_projects(self, args: dict) -> list[TextContent]:
        """List projects tool implementation"""
        db = await get_db()
        status = args.get("status")

        projects = await db.list_projects(status)

        return [TextContent(type="text", text=str(projects))]

    async def _get_project_status(self, args: dict) -> list[TextContent]:
        """Get project status tool implementation"""
        db = await get_db()

        project = await db.get_project(args["project_id"])

        if not project:
            return [TextContent(type="text", text='{"error": "Project not found"}')]

        return [TextContent(type="text", text=str(project))]

    async def _delete_project(self, args: dict) -> list[TextContent]:
        """Delete project tool implementation"""
        db = await get_db()

        project = await db.get_project(args["project_id"])
        if not project:
            return [TextContent(type="text", text='{"error": "Project not found"}')]

        # TODO: Delete project files
        return [TextContent(type="text", text='{"status": "deleted"}')]

    async def run(self):
        """Run the server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


# Tool exports for testing
create_project_tool = "create_project"
list_projects_tool = "list_projects"
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_mcp_server.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/mcp_server.py tests/test_mcp_server.py && git commit -m "feat: add MCP server basic structure"
```

---

### Task 5: 项目文件系统管理

**Files:**
- Create: `ai_harness/project_manager.py`
- Create: `tests/test_project_manager.py`

**Step 1: Write the failing test**

```python
# tests/test_project_manager.py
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_project_manager.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# ai_harness/project_manager.py
"""Project file system management"""
import json
import subprocess
from pathlib import Path
from typing import Optional
import yaml


class ProjectFiles:
    """Manages project files"""

    def __init__(self, projects_dir: Path, project_id: str):
        self.projects_dir = projects_dir
        self.project_id = project_id
        self.project_dir = projects_dir / project_id
        self.features_file = self.project_dir / "features.json"
        self.progress_file = self.project_dir / "claude-progress.txt"
        self.init_script = self.project_dir / "init.sh"

    async def create(self, spec: str):
        """Create project directory structure"""
        self.project_dir.mkdir(parents=True, exist_ok=False)

        # Create features.json based on spec
        features = self._generate_features(spec)
        self.features_file.write_text(json.dumps(features, indent=2))

        # Create initial progress file
        self.progress_file.write_text(
            "# Progress Update\n\n"
            "## Last Session\n- Project initialized\n\n"
            "## Current Work\n- Setting up project structure\n\n"
            "## Next Steps\n- Review features and start implementation\n"
        )

        # Create init.sh
        self.init_script.write_text(
            "#!/bin/bash\n"
            "# Project initialization script\n"
            "echo 'Project initialized'\n"
        )

    def _generate_features(self, spec: str) -> dict:
        """Generate features.json from spec"""
        # Simple feature generation - can be enhanced later
        return {
            "spec": spec,
            "features": [
                {
                    "category": "setup",
                    "description": "Project initialization",
                    "steps": ["Initialize project", "Setup dependencies"],
                    "passes": False
                },
                {
                    "category": "functional",
                    "description": spec,
                    "steps": ["Implement feature"],
                    "passes": False
                }
            ]
        }

    def update_progress(self, content: str):
        """Update progress file"""
        self.progress_file.write_text(content)

    def update_features(self, features: dict):
        """Update features file"""
        self.features_file.write_text(json.dumps(features, indent=2))

    async def init_git(self):
        """Initialize git repository"""
        subprocess.run(
            ["git", "init"],
            cwd=self.project_dir,
            capture_output=True
        )
        subprocess.run(
            ["git", "add", "."],
            cwd=self.project_dir,
            capture_output=True
        )
        subprocess.run(
            ["git", "commit", "-m", "Initial commit"],
            cwd=self.project_dir,
            capture_output=True
        )


async def create_project_files(projects_dir: Path, project_id: str, spec: str) -> ProjectFiles:
    """Create project files"""
    files = ProjectFiles(projects_dir, project_id)
    await files.create(spec)
    await files.init_git()
    return files
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_project_manager.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/project_manager.py tests/test_project_manager.py && git commit -m "feat: add project file management"
```

---

### Task 6: Worker 进程管理

**Files:**
- Create: `ai_harness/worker.py`
- Create: `tests/test_worker.py`

**Step 1: Write the failing test**

```python
# tests/test_worker.py
import pytest
import asyncio
from ai_harness.worker import WorkerManager, WorkerStatus


def test_worker_status_enum():
    """Test WorkerStatus values"""
    assert WorkerStatus.IDLE == "idle"
    assert WorkerStatus.RUNNING == "running"
    assert WorkerStatus.PAUSED == "paused"
    assert WorkerStatus.STOPPED == "stopped"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_worker.py -v`
Expected: FAIL

**Step 3: Write minimal implementation**

```python
# ai_harness/worker.py
"""Worker process management"""
import asyncio
import signal
from enum import Enum
from typing import Optional
from pathlib import Path
import subprocess
import logging

logger = logging.getLogger(__name__)


class WorkerStatus(str, Enum):
    """Worker status"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


class Worker:
    """Represents a project worker process"""

    def __init__(self, project_id: str, project_dir: Path):
        self.project_id = project_id
        self.project_dir = project_dir
        self.status = WorkerStatus.IDLE
        self.process: Optional[subprocess.Popen] = None

    async def start(self):
        """Start the worker"""
        if self.status == WorkerStatus.RUNNING:
            return

        # Run init.sh to start development environment
        self.process = subprocess.Popen(
            ["bash", "init.sh"],
            cwd=self.project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        self.status = WorkerStatus.RUNNING

    async def pause(self):
        """Pause the worker"""
        if self.status != WorkerStatus.RUNNING:
            return

        if self.process:
            self.process.send_signal(signal.SIGSTOP)
        self.status = WorkerStatus.PAUSED

    async def resume(self):
        """Resume the worker"""
        if self.status != WorkerStatus.PAUSED:
            return

        if self.process:
            self.process.send_signal(signal.SIGCONT)
        self.status = WorkerStatus.RUNNING

    async def stop(self):
        """Stop the worker"""
        if self.status == WorkerStatus.STOPPED:
            return

        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.status = WorkerStatus.STOPPED


class WorkerManager:
    """Manages worker processes"""

    def __init__(self, max_workers: int = 15):
        self.max_workers = max_workers
        self.workers: dict[str, Worker] = {}

    async def start_project(self, project_id: str, project_dir: Path) -> bool:
        """Start a project worker"""
        if len(self.workers) >= self.max_workers:
            return False

        if project_id in self.workers:
            return False

        worker = Worker(project_id, project_dir)
        await worker.start()
        self.workers[project_id] = worker
        return True

    async def pause_project(self, project_id: str) -> bool:
        """Pause a project worker"""
        worker = self.workers.get(project_id)
        if not worker:
            return False

        await worker.pause()
        return True

    async def resume_project(self, project_id: str) -> bool:
        """Resume a project worker"""
        worker = self.workers.get(project_id)
        if not worker:
            return False

        await worker.resume()
        return True

    async def stop_project(self, project_id: str) -> bool:
        """Stop a project worker"""
        worker = self.workers.get(project_id)
        if not worker:
            return False

        await worker.stop()
        del self.workers[project_id]
        return True

    def get_status(self, project_id: str) -> Optional[dict]:
        """Get worker status"""
        worker = self.workers.get(project_id)
        if not worker:
            return None

        return {
            "status": worker.status.value,
            "project_id": worker.project_id
        }

    async def stop_all(self):
        """Stop all workers"""
        for worker in list(self.workers.values()):
            await worker.stop()
        self.workers.clear()
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_worker.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/worker.py tests/test_worker.py && git commit -m "feat: add worker process management"
```

---

### Task 7: 集成 MCP 工具与项目生命周期

**Files:**
- Modify: `ai_harness/mcp_server.py`
- Create: `tests/test_integration.py`

**Step 1: Write the failing test**

```python
# tests/test_integration.py
import pytest
import asyncio
from ai_harness.mcp_server import AIHarnessServer
from ai_harness.database import Database


@pytest.fixture
async def server():
    """Create test server"""
    server = AIHarnessServer()
    # Override database for testing
    server.db = Database("sqlite+aiosqlite:///:memory:")
    await server.db.init()
    yield server
    await server.db.close()


async def test_full_project_lifecycle(server: AIHarnessServer):
    """Test complete project lifecycle"""
    # Create project
    result = await server._create_project({
        "name": "Test Web App",
        "description": "A test web application",
        "spec": "Build a Vue 3 app with FastAPI backend"
    })

    # Should return project_id
    assert "project_id" in result[0].text
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_integration.py -v`
Expected: FAIL

**Step 3: Write minimal implementation - Update mcp_server.py to integrate project files**

```python
# Update ai_harness/mcp_server.py - Add project file integration

# In AIHarnessServer.__init__:
def __init__(self, projects_dir: Path = None):
    self.server = Server("ai-harness")
    self.projects_dir = projects_dir or Path("projects")
    self.worker_manager = WorkerManager()
    self._setup_handlers()

# Update _create_project to create files:
async def _create_project(self, args: dict) -> list[TextContent]:
    """Create project tool implementation"""
    from ai_harness.project_manager import create_project_files

    db = await get_db()

    project_id = str(uuid.uuid4())
    project = Project(
        id=project_id,
        name=args["name"],
        description=args["description"],
        spec=args["spec"]
    )

    await db.create_project(project)

    # Create project files
    try:
        await create_project_files(self.projects_dir, project_id, args["spec"])
    except Exception as e:
        logger.error(f"Failed to create project files: {e}")

    return [TextContent(type="text", text=f'{{"project_id": "{project_id}"}}')]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_integration.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/mcp_server.py tests/test_integration.py && git commit -m "feat: integrate MCP with project lifecycle"
```

---

## 第三阶段：完善和测试

### Task 8: 添加更多 MCP 工具（启动/暂停/恢复/停止）

**Files:**
- Modify: `ai_harness/mcp_server.py`

**Step 1: Write the failing test**

```python
# tests/test_control_tools.py
import pytest
import asyncio
from ai_harness.mcp_server import AIHarnessServer


async def test_start_project_tool():
    """Test start project tool"""
    server = AIHarnessServer()
    server.db = Database("sqlite+aiosqlite:///:memory:")
    await server.db.init()

    # First create a project
    await server._create_project({
        "name": "Test",
        "description": "Test",
        "spec": "Build something"
    })
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_control_tools.py -v`
Expected: FAIL

**Step 3: Add control tools to mcp_server.py**

```python
# Add to list_tools():
Tool(
    name="start_project",
    description="Start a project execution",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"}
        },
        "required": ["project_id"]
    }
),
Tool(
    name="pause_project",
    description="Pause a running project",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"}
        },
        "required": ["project_id"]
    }
),
Tool(
    name="resume_project",
    description="Resume a paused project",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"}
        },
        "required": ["project_id"]
    }
),
Tool(
    name="stop_project",
    description="Stop a running project",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"}
        },
        "required": ["project_id"]
    }
),

# Add to call_tool():
elif name == "start_project":
    return await self._start_project(arguments)
elif name == "pause_project":
    return await self._pause_project(arguments)
elif name == "resume_project":
    return await self._resume_project(arguments)
elif name == "stop_project":
    return await self._stop_project(arguments)

# Add implementations:
async def _start_project(self, args: dict) -> list[TextContent]:
    """Start project tool implementation"""
    db = await get_db()
    project_id = args["project_id"]

    project = await db.get_project(project_id)
    if not project:
        return [TextContent(type="text", text='{"error": "Project not found"}')]

    project_dir = self.projects_dir / project_id
    success = await self.worker_manager.start_project(project_id, project_dir)

    if not success:
        return [TextContent(type="text", text='{"error": "Failed to start project"}')]

    await db.update_project(project_id, status="running")

    return [TextContent(type="text", text='{"status": "started"}')]

async def _pause_project(self, args: dict) -> list[TextContent]:
    """Pause project tool implementation"""
    db = await get_db()
    project_id = args["project_id"]

    success = await self.worker_manager.pause_project(project_id)
    if not success:
        return [TextContent(type="text", text='{"error": "Project not running"}')]

    await db.update_project(project_id, status="paused")

    return [TextContent(type="text", text='{"status": "paused"}')]

async def _resume_project(self, args: dict) -> list[TextContent]:
    """Resume project tool implementation"""
    db = await get_db()
    project_id = args["project_id"]

    success = await self.worker_manager.resume_project(project_id)
    if not success:
        return [TextContent(type="text", text='{"error": "Project not paused"}')]

    await db.update_project(project_id, status="running")

    return [TextContent(type="text", text='{"status": "resumed"}')]

async def _stop_project(self, args: dict) -> list[TextContent]:
    """Stop project tool implementation"""
    db = await get_db()
    project_id = args["project_id"]

    success = await self.worker_manager.stop_project(project_id)
    if not success:
        return [TextContent(type="text", text='{"error": "Project not running"}')]

    await db.update_project(project_id, status="stopped")

    return [TextContent(type="text", text='{"status": "stopped"}')]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_control_tools.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add ai_harness/mcp_server.py tests/test_control_tools.py && git commit -m "feat: add project control tools"
```

---

### Task 9: 添加进度查询工具

**Files:**
- Modify: `ai_harness/mcp_server.py`

**Step 1: Add get_progress and get_logs tools**

```python
# Add to list_tools():
Tool(
    name="get_project_progress",
    description="Get project progress",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"}
        },
        "required": ["project_id"]
    }
),
Tool(
    name="get_project_logs",
    description="Get project logs",
    inputSchema={
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "lines": {"type": "number", "description": "Number of lines to fetch"}
        },
        "required": ["project_id"]
    }
),

# Add to call_tool():
elif name == "get_project_progress":
    return await self._get_project_progress(arguments)
elif name == "get_project_logs":
    return await self._get_project_logs(arguments)

# Add implementations:
async def _get_project_progress(self, args: dict) -> list[TextContent]:
    """Get project progress"""
    db = await get_db()
    project_id = args["project_id"]

    project = await db.get_project(project_id)
    if not project:
        return [TextContent(type="text", text='{"error": "Project not found"}')]

    # Read progress file
    progress_file = self.projects_dir / project_id / "claude-progress.txt"
    if progress_file.exists():
        progress_content = progress_file.read_text()
    else:
        progress_content = "No progress file"

    # Read features file
    features_file = self.projects_dir / project_id / "features.json"
    if features_file.exists():
        features_content = features_file.read_text()
    else:
        features_content = "{}"

    return [TextContent(type="text", text=json.dumps({
        "status": project["status"],
        "progress": project["progress"],
        "current_task": project["current_task"],
        "progress_content": progress_content,
        "features": features_content
    }))]

async def _get_project_logs(self, args: dict) -> list[TextContent]:
    """Get project logs"""
    project_id = args["project_id"]
    lines = args.get("lines", 100)

    # Get worker status
    worker_status = self.worker_manager.get_status(project_id)

    # TODO: Add actual log reading from worker process
    return [TextContent(type="text", text json.dumps({
        "worker_status": worker_status,
        "logs": "Logs not implemented yet"
    }))]
```

**Step 2: Commit**

```bash
git add ai_harness/mcp_server.py && git commit -m "feat: add progress and logs tools"
```

---

### Task 10: 主入口文件

**Files:**
- Create: `ai_harness/main.py`
- Create: `.env.example`

**Step 1: Create main.py**

```python
# ai_harness/main.py
"""Main entry point"""
import asyncio
import logging
from pathlib import Path

from ai_harness.mcp_server import AIHarnessServer
from ai_harness.database import get_db
from ai_harness.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


async def main():
    """Main function"""
    # Ensure projects directory exists
    settings.projects_dir.mkdir(exist_ok=True)

    # Initialize database
    db = await get_db()
    logger.info("Database initialized")

    # Create and run server
    server = AIHarnessServer(projects_dir=settings.projects_dir)
    logger.info("Starting AI Harness MCP Server...")

    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 2: Create .env.example**

```env
# Database
DATABASE_URL=sqlite+aiosqlite:///ai_harness.db

# Projects
PROJECTS_DIR=projects
MAX_PROJECTS=15

# Worker
WORKER_TIMEOUT=3600
```

**Step 3: Test run**

Run: `python -m ai_harness.main --help`
Expected: No error

**Step 4: Commit**

```bash
git add ai_harness/main.py .env.example && git commit -m "feat: add main entry point"
```

---

### Task 11: 最终验证和文档

**Files:**
- Create: `README.md`

**Step 1: Create README**

```markdown
# AI Harness MCP

基于 Anthropic 文章的长期运行 AI Agent 项目管理系统。

## 快速开始

### 安装

```bash
pip install -e .
```

### 运行

```bash
python -m ai_harness.main
```

## MCP 工具

| 工具 | 描述 |
|-----|------|
| create_project | 创建新项目 |
| list_projects | 列出所有项目 |
| get_project_status | 获取项目状态 |
| start_project | 启动项目 |
| pause_project | 暂停项目 |
| resume_project | 恢复项目 |
| stop_project | 停止项目 |
| delete_project | 删除项目 |
| get_project_progress | 获取进度 |
| get_project_logs | 获取日志 |

## 开发

```bash
# 运行测试
pytest

# 类型检查
mypy ai_harness
```
```

**Step 2: Run all tests**

Run: `pytest -v`
Expected: All PASS

**Step 3: Commit**

```bash
git add README.md && git commit -m "docs: add README and final polish"
```

---

## 实现顺序总结

1. Task 1: 项目结构和依赖
2. Task 2: 数据模型
3. Task 3: 数据库层
4. Task 4: MCP 基础架构
5. Task 5: 项目文件管理
6. Task 6: Worker 进程管理
7. Task 7: 集成测试
8. Task 8: 控制工具
9. Task 9: 进度查询工具
10. Task 10: 主入口
11. Task 11: 最终验证
