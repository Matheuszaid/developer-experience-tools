"""
Project initialization commands for creating new projects from templates.
"""
from pathlib import Path
from typing import Optional, List
import shutil
import os

import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from generators.project_templates import ProjectTemplateGenerator

console = Console()
init_app = typer.Typer(help="Initialize new projects from templates")


@init_app.command()
def project(
    name: str = typer.Argument(..., help="Project name"),
    template: Optional[str] = typer.Option(
        None, "--template", "-t", help="Template to use (fastapi-microservice, django-app, legacy-migration)"
    ),
    interactive: bool = typer.Option(
        False, "--interactive", "-i", help="Interactive mode for project setup"
    ),
    output_dir: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output directory (default: current directory)"
    ),
    force: bool = typer.Option(
        False, "--force", "-f", help="Overwrite existing directory"
    ),
) -> None:
    """Initialize a new project from a template."""

    if interactive:
        template = _interactive_template_selection()
        name = Prompt.ask("Project name", default=name)

    if not template:
        template = "fastapi-microservice"  # Default template
        console.print(f"[yellow]No template specified, using default: {template}[/yellow]")

    output_path = Path(output_dir) if output_dir else Path.cwd()
    project_path = output_path / name

    # Check if directory exists
    if project_path.exists() and not force:
        if not Confirm.ask(f"Directory '{project_path}' already exists. Continue?"):
            raise typer.Exit()

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Generating project...", total=None)

            generator = ProjectTemplateGenerator()
            generator.create_project(
                template=template,
                name=name,
                output_path=project_path,
                force=force
            )

        console.print(Panel(
            f"[green]✅ Project '{name}' created successfully![/green]\n\n"
            f"[bold]Location:[/bold] {project_path}\n"
            f"[bold]Template:[/bold] {template}\n\n"
            f"[bold]Next steps:[/bold]\n"
            f"1. cd {name}\n"
            f"2. dx-tools setup-env\n"
            f"3. Start developing! 🚀",
            title="Project Created",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error creating project: {e}[/red]")
        raise typer.Exit(1)


@init_app.command()
def list_templates() -> None:
    """List available project templates."""
    templates = {
        "fastapi-microservice": "Modern FastAPI microservice with async support, Pydantic models, and OpenAPI",
        "django-app": "Django web application with modern project structure and best practices",
        "legacy-migration": "Template for migrating legacy PHP/Perl code to modern Python",
        "python-cli": "Command-line application with Click/Typer, rich output, and proper packaging",
        "data-pipeline": "Data processing pipeline with pandas, SQLAlchemy, and task scheduling",
        "payments-api": "Payment processing service with security best practices",
    }

    console.print("[bold]Available Project Templates:[/bold]\n")

    for template_name, description in templates.items():
        console.print(f"[green]• {template_name}[/green]")
        console.print(f"  {description}\n")

    console.print("[dim]Use: dx-tools init project <name> --template <template-name>[/dim]")


def _interactive_template_selection() -> str:
    """Interactive template selection."""
    templates = [
        ("fastapi-microservice", "FastAPI microservice"),
        ("django-app", "Django web application"),
        ("legacy-migration", "Legacy system migration"),
        ("python-cli", "Python CLI application"),
        ("data-pipeline", "Data processing pipeline"),
        ("payments-api", "Payment processing service"),
    ]

    console.print("[bold]Select a project template:[/bold]\n")

    for i, (key, name) in enumerate(templates, 1):
        console.print(f"  [green]{i}.[/green] {name}")

    while True:
        try:
            choice = typer.prompt("\nEnter template number")
            template_index = int(choice) - 1
            if 0 <= template_index < len(templates):
                return templates[template_index][0]
            else:
                console.print("[red]Invalid choice. Please try again.[/red]")
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


@init_app.command()
def config(
    project_dir: str = typer.Argument(".", help="Project directory"),
    add_docker: bool = typer.Option(False, "--docker", help="Add Docker configuration"),
    add_ci: bool = typer.Option(False, "--ci", help="Add CI/CD configuration"),
    add_pre_commit: bool = typer.Option(False, "--pre-commit", help="Add pre-commit hooks"),
) -> None:
    """Add configuration to an existing project."""
    project_path = Path(project_dir)

    if not project_path.exists():
        console.print(f"[red]Directory '{project_path}' does not exist[/red]")
        raise typer.Exit(1)

    generator = ProjectTemplateGenerator()

    if add_docker:
        console.print("Adding Docker configuration...")
        generator.add_docker_config(project_path)

    if add_ci:
        console.print("Adding CI/CD configuration...")
        generator.add_ci_config(project_path)

    if add_pre_commit:
        console.print("Adding pre-commit hooks...")
        generator.add_pre_commit_config(project_path)

    console.print("[green]✅ Configuration added successfully![/green]")


if __name__ == "__main__":
    init_app()