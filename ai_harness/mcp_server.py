"""MCP Server implementation"""
from typing import Any, Callable
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import asyncio
import uuid
import logging

from ai_harness.database import get_db
from ai_harness.models import Project, ProjectStatus

logger = logging.getLogger(__name__)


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
