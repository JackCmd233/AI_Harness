"""MCP Server implementation"""
from typing import Any, Callable
from pathlib import Path
import json
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import asyncio
import uuid
import logging

from ai_harness.database import get_db
from ai_harness.models import Project, ProjectStatus
from ai_harness.project_manager import create_project_files
from ai_harness.worker import WorkerManager

logger = logging.getLogger(__name__)


class AIHarnessServer:
    """AI Harness MCP Server"""

    def __init__(self, projects_dir: Path = None):
        self.server = Server("ai-harness")
        self.projects_dir = projects_dir or Path("projects")
        self.worker_manager = WorkerManager()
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
            elif name == "start_project":
                return await self._start_project(arguments)
            elif name == "pause_project":
                return await self._pause_project(arguments)
            elif name == "resume_project":
                return await self._resume_project(arguments)
            elif name == "stop_project":
                return await self._stop_project(arguments)
            elif name == "get_project_progress":
                return await self._get_project_progress(arguments)
            elif name == "get_project_logs":
                return await self._get_project_logs(arguments)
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

        # Create project files
        try:
            await create_project_files(self.projects_dir, project_id, args["spec"])
        except Exception as e:
            logger.error(f"Failed to create project files: {e}")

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

        # Stop worker if running
        await self.worker_manager.stop_project(args["project_id"])

        # TODO: Delete project files
        return [TextContent(type="text", text='{"status": "deleted"}')]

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

        return [TextContent(type="text", text=json.dumps({
            "worker_status": worker_status,
            "logs": "Logs not implemented yet"
        }))]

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
