"""
Development environment setup commands.
"""
import subprocess
import sys
from pathlib import Path
from typing import Optional, List
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

console = Console()
setup_app = typer.Typer(help="Setup development environment")


@setup_app.command()
def env(
    project_dir: str = typer.Argument(".", help="Project directory"),
    with_docker: bool = typer.Option(False, "--with-docker", help="Setup Docker environment"),
    with_database: bool = typer.Option(False, "--with-database", help="Setup database"),
    python_version: Optional[str] = typer.Option(None, "--python", help="Python version"),
    install_deps: bool = typer.Option(True, "--install-deps/--skip-deps", help="Install dependencies"),
    setup_git: bool = typer.Option(True, "--git/--no-git", help="Initialize git repository"),
) -> None:
    """Setup complete development environment."""

    project_path = Path(project_dir).resolve()

    if not project_path.exists():
        console.print(f"[red]Directory '{project_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print(f"[blue]Setting up development environment in {project_path}[/blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Setup virtual environment
        if (project_path / "requirements.txt").exists() or (project_path / "pyproject.toml").exists():
            task = progress.add_task("Setting up Python virtual environment...", total=None)
            _setup_python_env(project_path, python_version, install_deps)

        # Setup git repository
        if setup_git and not (project_path / ".git").exists():
            task = progress.add_task("Initializing git repository...", total=None)
            _setup_git_repo(project_path)

        # Setup Docker
        if with_docker:
            task = progress.add_task("Setting up Docker environment...", total=None)
            _setup_docker_env(project_path)

        # Setup database
        if with_database:
            task = progress.add_task("Setting up database...", total=None)
            _setup_database(project_path)

        # Setup pre-commit hooks
        if (project_path / ".pre-commit-config.yaml").exists():
            task = progress.add_task("Installing pre-commit hooks...", total=None)
            _setup_pre_commit(project_path)

    console.print(Panel(
        "[green]✅ Development environment setup complete![/green]\n\n"
        "[bold]Next steps:[/bold]\n"
        "1. Activate virtual environment: source .venv/bin/activate\n"
        "2. Start development server\n"
        "3. Begin coding! 🚀",
        title="Setup Complete",
        border_style="green"
    ))


@setup_app.command()
def database(
    db_type: str = typer.Option("postgresql", "--type", help="Database type (postgresql, mysql, sqlite)"),
    db_name: str = typer.Option("devdb", "--name", help="Database name"),
    with_migrations: bool = typer.Option(True, "--migrations/--no-migrations", help="Setup migrations"),
    with_test_data: bool = typer.Option(False, "--test-data", help="Load test data"),
) -> None:
    """Setup database for development."""

    console.print(f"[blue]Setting up {db_type} database '{db_name}'[/blue]")

    if db_type == "postgresql":
        _setup_postgresql(db_name, with_migrations, with_test_data)
    elif db_type == "mysql":
        _setup_mysql(db_name, with_migrations, with_test_data)
    elif db_type == "sqlite":
        _setup_sqlite(db_name, with_migrations, with_test_data)
    else:
        console.print(f"[red]Unsupported database type: {db_type}[/red]")
        raise typer.Exit(1)


@setup_app.command()
def hooks(
    project_dir: str = typer.Argument(".", help="Project directory"),
    strict: bool = typer.Option(False, "--strict", help="Use strict pre-commit configuration"),
    team_config: bool = typer.Option(False, "--team-config", help="Use team-wide configuration"),
) -> None:
    """Setup pre-commit hooks and code quality tools."""

    project_path = Path(project_dir).resolve()

    # Create pre-commit config
    pre_commit_config = _get_pre_commit_config(strict, team_config)

    config_path = project_path / ".pre-commit-config.yaml"
    config_path.write_text(pre_commit_config)

    # Install pre-commit
    try:
        subprocess.run([
            sys.executable, "-m", "pip", "install", "pre-commit"
        ], check=True, cwd=project_path)

        subprocess.run([
            "pre-commit", "install"
        ], check=True, cwd=project_path)

        console.print("[green]✅ Pre-commit hooks installed successfully![/green]")
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Error setting up pre-commit hooks: {e}[/red]")
        raise typer.Exit(1)


def _setup_python_env(project_path: Path, python_version: Optional[str], install_deps: bool) -> None:
    """Setup Python virtual environment."""

    venv_path = project_path / ".venv"

    if not venv_path.exists():
        python_cmd = f"python{python_version}" if python_version else "python3"

        try:
            subprocess.run([
                python_cmd, "-m", "venv", str(venv_path)
            ], check=True, cwd=project_path)
        except subprocess.CalledProcessError:
            console.print("[red]Failed to create virtual environment[/red]")
            return

    if install_deps:
        pip_cmd = str(venv_path / "bin" / "pip")

        # Install from pyproject.toml if it exists
        if (project_path / "pyproject.toml").exists():
            try:
                subprocess.run([
                    pip_cmd, "install", "-e", "."
                ], check=True, cwd=project_path)
            except subprocess.CalledProcessError:
                console.print("[yellow]Warning: Failed to install from pyproject.toml[/yellow]")

        # Install from requirements.txt if it exists
        elif (project_path / "requirements.txt").exists():
            try:
                subprocess.run([
                    pip_cmd, "install", "-r", "requirements.txt"
                ], check=True, cwd=project_path)
            except subprocess.CalledProcessError:
                console.print("[yellow]Warning: Failed to install requirements[/yellow]")


def _setup_git_repo(project_path: Path) -> None:
    """Initialize git repository."""
    try:
        subprocess.run([
            "git", "init"
        ], check=True, cwd=project_path)

        # Create initial commit if there are files
        if list(project_path.glob("*")):
            subprocess.run([
                "git", "add", "."
            ], check=True, cwd=project_path)

            subprocess.run([
                "git", "commit", "-m", "Initial commit"
            ], check=True, cwd=project_path)

    except subprocess.CalledProcessError:
        console.print("[yellow]Warning: Failed to setup git repository[/yellow]")


def _setup_docker_env(project_path: Path) -> None:
    """Setup Docker development environment."""
    if (project_path / "docker-compose.yml").exists():
        try:
            subprocess.run([
                "docker-compose", "up", "-d"
            ], check=True, cwd=project_path)
        except subprocess.CalledProcessError:
            console.print("[yellow]Warning: Failed to start Docker services[/yellow]")


def _setup_database(project_path: Path) -> None:
    """Setup database from project configuration."""
    # This would analyze project files to determine database setup
    console.print("[blue]Database setup would be configured based on project type[/blue]")


def _setup_pre_commit(project_path: Path) -> None:
    """Setup pre-commit hooks."""
    try:
        subprocess.run([
            "pre-commit", "install"
        ], check=True, cwd=project_path)
    except subprocess.CalledProcessError:
        console.print("[yellow]Warning: Failed to install pre-commit hooks[/yellow]")


def _setup_postgresql(db_name: str, with_migrations: bool, with_test_data: bool) -> None:
    """Setup PostgreSQL database."""
    console.print(f"[blue]PostgreSQL setup for {db_name} (simulated)[/blue]")
    # Implementation would create actual database


def _setup_mysql(db_name: str, with_migrations: bool, with_test_data: bool) -> None:
    """Setup MySQL database."""
    console.print(f"[blue]MySQL setup for {db_name} (simulated)[/blue]")


def _setup_sqlite(db_name: str, with_migrations: bool, with_test_data: bool) -> None:
    """Setup SQLite database."""
    console.print(f"[blue]SQLite setup for {db_name} (simulated)[/blue]")


def _get_pre_commit_config(strict: bool, team_config: bool) -> str:
    """Get pre-commit configuration."""

    base_config = """repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict

  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
"""

    if strict:
        base_config += """
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]

  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.5
    hooks:
      - id: bandit
        args: ['-r', '.']
"""

    return base_config


if __name__ == "__main__":
    setup_app()