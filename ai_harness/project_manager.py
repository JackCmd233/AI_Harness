"""Project file system management"""
import json
import subprocess
from pathlib import Path
from typing import Optional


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
