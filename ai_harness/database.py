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
