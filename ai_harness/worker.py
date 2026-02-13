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
