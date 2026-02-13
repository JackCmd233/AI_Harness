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
