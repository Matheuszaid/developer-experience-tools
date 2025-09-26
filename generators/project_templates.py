"""
Project template generator for creating new projects from predefined templates.
"""
import os
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
import json

from jinja2 import Environment, FileSystemLoader, Template


class ProjectTemplateGenerator:
    """Generates complete project structures from templates."""

    def __init__(self):
        self.templates_dir = Path(__file__).parent / "templates"
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )

    def create_project(
        self,
        template: str,
        name: str,
        output_path: Path,
        force: bool = False,
        **kwargs: Any
    ) -> None:
        """Create a new project from template."""

        if output_path.exists() and not force:
            raise ValueError(f"Directory {output_path} already exists. Use --force to overwrite.")

        if output_path.exists() and force:
            shutil.rmtree(output_path)

        output_path.mkdir(parents=True, exist_ok=True)

        # Get template configuration
        template_config = self._get_template_config(template)

        # Merge kwargs with default context
        context = {
            'project_name': name,
            'project_name_snake': name.lower().replace('-', '_'),
            'project_name_pascal': ''.join(word.capitalize() for word in name.replace('-', '_').split('_')),
            **template_config.get('context', {}),
            **kwargs
        }

        # Generate project files
        self._generate_files(template, context, output_path)

        # Copy static files
        self._copy_static_files(template, output_path)

        # Set executable permissions where needed
        self._set_permissions(output_path, template_config)

    def _get_template_config(self, template: str) -> Dict[str, Any]:
        """Get template configuration."""
        configs = {
            'fastapi-microservice': {
                'context': {
                    'description': 'A modern FastAPI microservice',
                    'python_version': '3.9',
                    'fastapi_version': '0.104.0',
                    'has_database': True,
                    'has_auth': True,
                    'has_tests': True,
                    'has_docker': True
                },
                'executable_files': ['scripts/start.sh', 'scripts/test.sh']
            },
            'django-app': {
                'context': {
                    'description': 'A Django web application',
                    'python_version': '3.9',
                    'django_version': '4.2',
                    'has_database': True,
                    'has_auth': True,
                    'has_tests': True
                }
            },
            'legacy-migration': {
                'context': {
                    'description': 'Legacy system migration project',
                    'python_version': '3.9',
                    'source_language': 'php',
                    'has_compatibility_layer': True,
                    'has_parallel_testing': True
                }
            },
            'python-cli': {
                'context': {
                    'description': 'A Python CLI application',
                    'python_version': '3.9',
                    'has_rich_output': True,
                    'has_config': True,
                    'has_tests': True
                },
                'executable_files': ['scripts/install.sh']
            },
            'data-pipeline': {
                'context': {
                    'description': 'Data processing pipeline',
                    'python_version': '3.9',
                    'has_pandas': True,
                    'has_sqlalchemy': True,
                    'has_scheduler': True
                }
            },
            'payments-api': {
                'context': {
                    'description': 'Payment processing API service',
                    'python_version': '3.9',
                    'fastapi_version': '0.104.0',
                    'has_security': True,
                    'has_encryption': True,
                    'has_audit_logs': True,
                    'has_compliance': True
                }
            }
        }

        return configs.get(template, {'context': {}})

    def _generate_files(self, template: str, context: Dict[str, Any], output_path: Path) -> None:
        """Generate files from Jinja2 templates."""

        # For now, create basic file structure based on template type
        if template == 'fastapi-microservice':
            self._create_fastapi_structure(context, output_path)
        elif template == 'django-app':
            self._create_django_structure(context, output_path)
        elif template == 'legacy-migration':
            self._create_migration_structure(context, output_path)
        elif template == 'python-cli':
            self._create_cli_structure(context, output_path)
        elif template == 'payments-api':
            self._create_payments_structure(context, output_path)
        else:
            self._create_basic_structure(context, output_path)

    def _create_fastapi_structure(self, context: Dict[str, Any], output_path: Path) -> None:
        """Create FastAPI microservice structure."""

        # Create directories
        dirs = [
            'app', 'app/api', 'app/core', 'app/models', 'app/services',
            'app/schemas', 'app/utils', 'tests', 'tests/unit', 'tests/integration',
            'scripts', 'docker', 'docs'
        ]

        for dir_name in dirs:
            (output_path / dir_name).mkdir(parents=True, exist_ok=True)

        # Create main application files
        files = {
            'app/__init__.py': '',
            'app/main.py': self._get_fastapi_main_template(context),
            'app/api/__init__.py': '',
            'app/api/router.py': self._get_fastapi_router_template(context),
            'app/core/__init__.py': '',
            'app/core/config.py': self._get_fastapi_config_template(context),
            'app/core/database.py': self._get_fastapi_database_template(context),
            'app/models/__init__.py': '',
            'app/schemas/__init__.py': '',
            'app/services/__init__.py': '',
            'requirements.txt': self._get_fastapi_requirements(context),
            'pyproject.toml': self._get_fastapi_pyproject(context),
            'Dockerfile': self._get_dockerfile_template(context),
            'docker-compose.yml': self._get_docker_compose_template(context),
            '.env.example': self._get_env_template(context),
            '.gitignore': self._get_gitignore_template(),
            'README.md': self._get_fastapi_readme_template(context),
            'scripts/start.sh': '#!/bin/bash\nuvicorn app.main:app --host 0.0.0.0 --port 8000 --reload',
            'scripts/test.sh': '#!/bin/bash\npytest tests/ -v --cov=app'
        }

        for file_path, content in files.items():
            full_path = output_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)

    def _create_migration_structure(self, context: Dict[str, Any], output_path: Path) -> None:
        """Create legacy migration project structure."""

        dirs = [
            'src/legacy', 'src/modern', 'src/compat', 'tests/unit', 'tests/integration',
            'tests/parallel', 'migration', 'migration/scripts', 'migration/data',
            'docs', 'tools'
        ]

        for dir_name in dirs:
            (output_path / dir_name).mkdir(parents=True, exist_ok=True)

        files = {
            'src/__init__.py': '',
            'src/legacy/__init__.py': '',
            'src/modern/__init__.py': '',
            'src/compat/__init__.py': '',
            'migration/plan.md': self._get_migration_plan_template(context),
            'migration/scripts/migrate.py': self._get_migration_script_template(context),
            'migration/scripts/rollback.py': self._get_rollback_script_template(context),
            'README.md': self._get_migration_readme_template(context),
            'pyproject.toml': self._get_migration_pyproject(context),
            '.gitignore': self._get_gitignore_template(),
        }

        for file_path, content in files.items():
            full_path = output_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)

    def _copy_static_files(self, template: str, output_path: Path) -> None:
        """Copy static files that don't need templating."""
        # Implementation would copy static assets
        pass

    def _set_permissions(self, output_path: Path, template_config: Dict[str, Any]) -> None:
        """Set executable permissions on specified files."""
        executable_files = template_config.get('executable_files', [])
        for file_path in executable_files:
            full_path = output_path / file_path
            if full_path.exists():
                os.chmod(full_path, 0o755)

    def add_docker_config(self, project_path: Path) -> None:
        """Add Docker configuration to existing project."""
        # Implementation for adding Docker files
        pass

    def add_ci_config(self, project_path: Path) -> None:
        """Add CI/CD configuration to existing project."""
        # Implementation for adding CI files
        pass

    def add_pre_commit_config(self, project_path: Path) -> None:
        """Add pre-commit hooks to existing project."""
        # Implementation for adding pre-commit configuration
        pass

    # Template content methods
    def _get_fastapi_main_template(self, context: Dict[str, Any]) -> str:
        return f'''"""
{context['project_name']} - {context['description']}
"""
from fastapi import FastAPI
from app.api.router import api_router
from app.core.config import settings

app = FastAPI(
    title="{context['project_name']}",
    description="{context['description']}",
    version="1.0.0",
    openapi_url="/api/openapi.json" if settings.ENVIRONMENT == "development" else None,
)

app.include_router(api_router, prefix="/api")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {{"status": "healthy", "service": "{context['project_name']}"}}
'''

    def _get_fastapi_config_template(self, context: Dict[str, Any]) -> str:
        return '''"""Application configuration."""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings."""

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql://user:password@localhost/dbname"
    SECRET_KEY: str = "your-secret-key-here"
    API_KEY: str = ""

    class Config:
        env_file = ".env"

settings = Settings()
'''

    def _get_fastapi_requirements(self, context: Dict[str, Any]) -> str:
        return f'''fastapi=={context.get('fastapi_version', '0.104.0')}
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0
sqlalchemy==2.0.23
alembic==1.13.1
psycopg2-binary==2.9.9
httpx==0.25.2
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
black==23.11.0
isort==5.12.0
ruff==0.1.6
mypy==1.7.0
'''

    def _get_fastapi_pyproject(self, context: Dict[str, Any]) -> str:
        return f'''[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "{context['project_name']}"
version = "1.0.0"
description = "{context['description']}"
requires-python = ">={context['python_version']}"
dependencies = [
    "fastapi>={context.get('fastapi_version', '0.104.0')}",
    "uvicorn[standard]>=0.24.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "sqlalchemy>=2.0.23",
]

[tool.black]
line-length = 88
target-version = ['py39']

[tool.isort]
profile = "black"

[tool.ruff]
target-version = "py39"
line-length = 88
'''

    def _get_migration_readme_template(self, context: Dict[str, Any]) -> str:
        return f'''# {context['project_name']} - Legacy Migration Project

This project manages the migration from legacy {context.get('source_language', 'PHP')} system to modern Python implementation.

## Migration Strategy

### Phase 1: Analysis and Compatibility Layer
- [ ] Analyze legacy codebase
- [ ] Create compatibility wrappers
- [ ] Implement parallel testing

### Phase 2: Gradual Migration
- [ ] Migrate core business logic
- [ ] Update data access layer
- [ ] Implement new APIs

### Phase 3: Validation and Cutover
- [ ] Performance testing
- [ ] User acceptance testing
- [ ] Production cutover

## Quick Start

```bash
# Setup development environment
pip install -e .

# Run migration analysis
python migration/scripts/analyze.py

# Execute migration
python migration/scripts/migrate.py

# Run parallel tests
python migration/scripts/test_parallel.py
```

## Project Structure

- `src/legacy/` - Legacy system wrappers
- `src/modern/` - New Python implementation
- `src/compat/` - Compatibility layer
- `migration/` - Migration scripts and data
- `tests/parallel/` - Parallel testing suite

## Migration Progress

Track progress in [migration/plan.md](migration/plan.md)
'''

    def _get_gitignore_template(self) -> str:
        return '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Environment variables
.env
.env.local

# Database
*.db
*.sqlite3

# Logs
*.log

# Coverage
.coverage
htmlcov/

# pytest
.pytest_cache/

# mypy
.mypy_cache/
.dmypy.json
dmypy.json
'''

    def _create_basic_structure(self, context: Dict[str, Any], output_path: Path) -> None:
        """Create basic Python project structure."""

        dirs = ['src', 'tests', 'docs']
        for dir_name in dirs:
            (output_path / dir_name).mkdir(parents=True, exist_ok=True)

        files = {
            'src/__init__.py': '',
            'tests/__init__.py': '',
            'README.md': f"# {context['project_name']}\n\n{context.get('description', 'A Python project')}",
            'pyproject.toml': self._get_basic_pyproject(context),
            '.gitignore': self._get_gitignore_template(),
        }

        for file_path, content in files.items():
            (output_path / file_path).write_text(content)

    def _get_basic_pyproject(self, context: Dict[str, Any]) -> str:
        return f'''[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "{context['project_name']}"
version = "1.0.0"
description = "{context.get('description', 'A Python project')}"
requires-python = ">={context.get('python_version', '3.9')}"
'''

    # Placeholder methods for other templates
    def _create_django_structure(self, context, output_path): pass
    def _create_cli_structure(self, context, output_path): pass
    def _create_payments_structure(self, context, output_path): pass
    def _get_fastapi_router_template(self, context): return "# API router placeholder"
    def _get_fastapi_database_template(self, context): return "# Database configuration placeholder"
    def _get_dockerfile_template(self, context): return "# Dockerfile placeholder"
    def _get_docker_compose_template(self, context): return "# Docker Compose placeholder"
    def _get_env_template(self, context): return "# Environment variables placeholder"
    def _get_fastapi_readme_template(self, context): return f"# {context['project_name']}\n\nFastAPI microservice"
    def _get_migration_plan_template(self, context): return "# Migration Plan\n\nTBD"
    def _get_migration_script_template(self, context): return "# Migration script placeholder"
    def _get_rollback_script_template(self, context): return "# Rollback script placeholder"
    def _get_migration_pyproject(self, context): return self._get_basic_pyproject(context)
'''

</invoke>