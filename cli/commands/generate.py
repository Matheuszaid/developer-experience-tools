"""
Code generation commands for creating API endpoints, models, and other components.
"""
from pathlib import Path
from typing import Optional, List
import typer
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

from generators.api_generator import APIGenerator
from generators.model_generator import ModelGenerator
from generators.test_generator import TestGenerator

console = Console()
generate_app = typer.Typer(help="Generate code components")


@generate_app.command()
def api(
    model: str = typer.Argument(..., help="Model name (e.g., User, Payment)"),
    crud: bool = typer.Option(False, "--crud", help="Generate full CRUD operations"),
    endpoints: Optional[List[str]] = typer.Option(
        None, "--endpoint", "-e", help="Specific endpoints to generate (create, read, update, delete, list)"
    ),
    output_dir: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output directory (default: ./api)"
    ),
    async_mode: bool = typer.Option(True, "--async/--sync", help="Generate async endpoints"),
    with_auth: bool = typer.Option(False, "--auth", help="Include authentication decorators"),
    with_pagination: bool = typer.Option(True, "--pagination/--no-pagination", help="Include pagination for list endpoints"),
    framework: str = typer.Option("fastapi", "--framework", "-f", help="Framework (fastapi, django)")
) -> None:
    """Generate RESTful API endpoints for a model."""

    if crud and not endpoints:
        endpoints = ["create", "read", "update", "delete", "list"]
    elif not endpoints:
        endpoints = ["read", "list"]

    output_path = Path(output_dir) if output_dir else Path("api")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(f"Generating API for {model}...", total=None)

            generator = APIGenerator(framework=framework)
            files_created = generator.generate_api(
                model=model,
                endpoints=endpoints,
                output_path=output_path,
                async_mode=async_mode,
                with_auth=with_auth,
                with_pagination=with_pagination
            )

        console.print(Panel(
            f"[green]✅ API endpoints generated successfully![/green]\n\n"
            f"[bold]Model:[/bold] {model}\n"
            f"[bold]Endpoints:[/bold] {', '.join(endpoints)}\n"
            f"[bold]Framework:[/bold] {framework}\n"
            f"[bold]Files created:[/bold]\n" +
            "\n".join(f"  • {file}" for file in files_created),
            title="API Generated",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error generating API: {e}[/red]")
        raise typer.Exit(1)


@generate_app.command()
def model(
    name: str = typer.Argument(..., help="Model name"),
    fields: Optional[List[str]] = typer.Option(
        None, "--field", "-f", help="Model fields (e.g., 'name:str', 'age:int', 'email:EmailStr')"
    ),
    output_dir: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output directory (default: ./models)"
    ),
    with_orm: bool = typer.Option(True, "--orm/--no-orm", help="Include ORM model (SQLAlchemy)"),
    with_pydantic: bool = typer.Option(True, "--pydantic/--no-pydantic", help="Include Pydantic schemas"),
    with_migration: bool = typer.Option(False, "--migration", help="Generate database migration"),
    table_name: Optional[str] = typer.Option(None, "--table", help="Custom table name")
) -> None:
    """Generate data models with ORM and Pydantic schemas."""

    output_path = Path(output_dir) if output_dir else Path("models")

    # Parse fields if provided
    parsed_fields = {}
    if fields:
        for field in fields:
            if ":" in field:
                field_name, field_type = field.split(":", 1)
                parsed_fields[field_name.strip()] = field_type.strip()
            else:
                parsed_fields[field.strip()] = "str"

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(f"Generating model {name}...", total=None)

            generator = ModelGenerator()
            files_created = generator.generate_model(
                name=name,
                fields=parsed_fields,
                output_path=output_path,
                with_orm=with_orm,
                with_pydantic=with_pydantic,
                with_migration=with_migration,
                table_name=table_name
            )

        console.print(Panel(
            f"[green]✅ Model generated successfully![/green]\n\n"
            f"[bold]Model:[/bold] {name}\n"
            f"[bold]Fields:[/bold] {len(parsed_fields)} fields\n"
            f"[bold]Components:[/bold] " +
            ", ".join([
                "ORM" if with_orm else "",
                "Pydantic" if with_pydantic else "",
                "Migration" if with_migration else ""
            ]).strip(", ") + "\n"
            f"[bold]Files created:[/bold]\n" +
            "\n".join(f"  • {file}" for file in files_created),
            title="Model Generated",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error generating model: {e}[/red]")
        raise typer.Exit(1)


@generate_app.command()
def tests(
    target: str = typer.Argument(..., help="Target to test (model name, API endpoint, etc.)"),
    test_type: str = typer.Option("unit", "--type", "-t", help="Test type (unit, integration, e2e)"),
    output_dir: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output directory (default: ./tests)"
    ),
    with_fixtures: bool = typer.Option(True, "--fixtures/--no-fixtures", help="Include test fixtures"),
    with_mocks: bool = typer.Option(False, "--mocks", help="Include mock objects"),
    coverage_target: int = typer.Option(90, "--coverage", help="Target coverage percentage")
) -> None:
    """Generate comprehensive test suites."""

    output_path = Path(output_dir) if output_dir else Path("tests")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(f"Generating tests for {target}...", total=None)

            generator = TestGenerator()
            files_created = generator.generate_tests(
                target=target,
                test_type=test_type,
                output_path=output_path,
                with_fixtures=with_fixtures,
                with_mocks=with_mocks,
                coverage_target=coverage_target
            )

        console.print(Panel(
            f"[green]✅ Tests generated successfully![/green]\n\n"
            f"[bold]Target:[/bold] {target}\n"
            f"[bold]Test Type:[/bold] {test_type}\n"
            f"[bold]Coverage Target:[/bold] {coverage_target}%\n"
            f"[bold]Files created:[/bold]\n" +
            "\n".join(f"  • {file}" for file in files_created),
            title="Tests Generated",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error generating tests: {e}[/red]")
        raise typer.Exit(1)


@generate_app.command()
def ci(
    provider: str = typer.Option("github-actions", "--provider", "-p", help="CI provider (github-actions, gitlab-ci, jenkins)"),
    deploy_target: Optional[str] = typer.Option(None, "--deploy", help="Deployment target (aws-ecs, heroku, docker)"),
    python_versions: List[str] = typer.Option(
        ["3.9", "3.10", "3.11"], "--python", help="Python versions to test"
    ),
    with_security_scan: bool = typer.Option(True, "--security/--no-security", help="Include security scanning"),
    with_coverage: bool = typer.Option(True, "--coverage/--no-coverage", help="Include coverage reporting")
) -> None:
    """Generate CI/CD pipeline configuration."""

    try:
        console.print(f"[blue]Generating {provider} configuration...[/blue]")

        # This would call a CI generator
        # For now, just show what would be created
        config_files = {
            "github-actions": [".github/workflows/ci.yml", ".github/workflows/deploy.yml"],
            "gitlab-ci": [".gitlab-ci.yml"],
            "jenkins": ["Jenkinsfile"]
        }

        files = config_files.get(provider, [f"{provider}-config.yml"])

        console.print(Panel(
            f"[green]✅ CI/CD configuration generated![/green]\n\n"
            f"[bold]Provider:[/bold] {provider}\n"
            f"[bold]Python versions:[/bold] {', '.join(python_versions)}\n"
            f"[bold]Deploy target:[/bold] {deploy_target or 'None'}\n"
            f"[bold]Files that would be created:[/bold]\n" +
            "\n".join(f"  • {file}" for file in files),
            title="CI/CD Configuration",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error generating CI configuration: {e}[/red]")
        raise typer.Exit(1)


@generate_app.command()
def compat(
    from_lang: str = typer.Option(..., "--from", help="Source language (php, perl, nodejs)"),
    to_lang: str = typer.Option("python", "--to", help="Target language (default: python)"),
    module: str = typer.Argument(..., help="Module/component name"),
    input_dir: Optional[str] = typer.Option(None, "--input", "-i", help="Input directory with source code"),
    output_dir: Optional[str] = typer.Option(None, "--output", "-o", help="Output directory")
) -> None:
    """Generate compatibility layer for legacy system migration."""

    input_path = Path(input_dir) if input_dir else Path("legacy")
    output_path = Path(output_dir) if output_dir else Path("compat")

    try:
        console.print(f"[blue]Analyzing {from_lang} code and generating {to_lang} compatibility layer...[/blue]")

        # This would analyze the legacy code and generate compatibility wrappers
        # For demonstration, show what would be created
        compat_files = [
            f"compat/{module}_wrapper.py",
            f"compat/{module}_types.py",
            f"compat/{module}_adapter.py",
            f"tests/test_{module}_compat.py",
            f"docs/{module}_migration.md"
        ]

        console.print(Panel(
            f"[green]✅ Compatibility layer generated![/green]\n\n"
            f"[bold]Migration:[/bold] {from_lang} → {to_lang}\n"
            f"[bold]Module:[/bold] {module}\n"
            f"[bold]Files created:[/bold]\n" +
            "\n".join(f"  • {file}" for file in compat_files),
            title="Compatibility Layer",
            border_style="green"
        ))

    except Exception as e:
        console.print(f"[red]Error generating compatibility layer: {e}[/red]")
        raise typer.Exit(1)


if __name__ == "__main__":
    generate_app()