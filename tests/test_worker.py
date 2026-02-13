import pytest
import asyncio
from ai_harness.worker import WorkerManager, WorkerStatus


def test_worker_status_enum():
    """Test WorkerStatus values"""
    assert WorkerStatus.IDLE == "idle"
    assert WorkerStatus.RUNNING == "running"
    assert WorkerStatus.PAUSED == "paused"
    assert WorkerStatus.STOPPED == "stopped"
