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
