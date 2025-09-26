"""
Main CLI application entry point for DX Tools.
"""
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from cli.commands.init import init_app
from cli.commands.generate import generate_app
from cli.commands.setup import setup_app
from cli.commands.check import check_app
from cli.commands.docs import docs_app
from cli.commands.monitor import monitor_app
from cli.commands.team import team_app
from cli.commands.security import security_app

console = Console()

app = typer.Typer(
    name="dx-tools",
    help="Developer Experience Tools Suite - Accelerate your development workflow",
    rich_markup_mode="rich",
    no_args_is_help=True,
)

app.add_typer(init_app, name="init", help="Initialize new projects from templates")
app.add_typer(generate_app, name="generate", help="Generate code components")
app.add_typer(setup_app, name="setup-env", help="Setup development environment")
app.add_typer(check_app, name="check", help="Run code quality checks")
app.add_typer(docs_app, name="docs", help="Generate and manage documentation")
app.add_typer(monitor_app, name="monitor", help="Performance monitoring and profiling tools")
app.add_typer(team_app, name="team", help="Team collaboration and onboarding tools")
app.add_typer(security_app, name="security", help="Security and compliance automation")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Optional[bool] = typer.Option(
        None, "--version", "-v", help="Show version information"
    ),
) -> None:
    """
    DX Tools - Developer Experience Tools Suite

    Accelerate your development workflow with smart automation,
    code generation, and environment setup tools.
    """
    if version:
        from cli import __version__
        console.print(f"DX Tools version {__version__}")
        return

    if ctx.invoked_subcommand is None:
        # Show welcome message and available commands
        welcome_text = Text()
        welcome_text.append("🚀 Welcome to DX Tools", style="bold blue")
        welcome_text.append("\n\nDeveloper Experience Tools Suite for modern Python development")

        panel = Panel(
            welcome_text,
            title="DX Tools",
            subtitle="Type 'dx-tools --help' for available commands",
            border_style="blue",
        )
        console.print(panel)

        # Show quick examples
        console.print("\n[bold green]Quick Start Examples:[/bold green]")
        console.print("  [dim]# Initialize a new FastAPI project[/dim]")
        console.print("  dx-tools init --template fastapi-microservice my-api")
        console.print("\n  [dim]# Generate CRUD endpoints[/dim]")
        console.print("  dx-tools generate api --model User --crud")
        console.print("\n  [dim]# Setup development environment[/dim]")
        console.print("  dx-tools setup-env --with-docker")
        console.print("\n  [dim]# Run quality checks[/dim]")
        console.print("  dx-tools check --fix")
        console.print("\n  [dim]# Monitor system performance[/dim]")
        console.print("  dx-tools monitor system --duration 300")
        console.print("\n  [dim]# Run security scan[/dim]")
        console.print("  dx-tools security scan --output ./reports")
        console.print("\n  [dim]# Setup team onboarding[/dim]")
        console.print("  dx-tools team init")


@app.command()
def status() -> None:
    """Show current project status and configuration."""
    cwd = Path.cwd()

    console.print(f"[bold]Current Directory:[/bold] {cwd}")

    # Check for common project files
    project_files = {
        "pyproject.toml": "Python project configuration",
        "requirements.txt": "Python dependencies",
        "package.json": "Node.js project",
        "Dockerfile": "Docker configuration",
        "docker-compose.yml": "Docker Compose setup",
        ".pre-commit-config.yaml": "Pre-commit hooks",
        ".github/workflows": "GitHub Actions",
    }

    found_files = []
    for file_name, description in project_files.items():
        file_path = cwd / file_name
        if file_path.exists():
            found_files.append(f"✅ {file_name} - {description}")
        else:
            found_files.append(f"❌ {file_name} - {description}")

    console.print("\n[bold]Project Files:[/bold]")
    for file_info in found_files:
        console.print(f"  {file_info}")


if __name__ == "__main__":
    app()