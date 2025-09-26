"""
Documentation generation and management commands.
"""
import ast
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel

console = Console()
docs_app = typer.Typer(help="Generate and manage documentation")


@docs_app.command()
def generate(
    source_dir: str = typer.Argument(".", help="Source directory to document"),
    output_dir: str = typer.Option("docs", "--output", "-o", help="Output directory for documentation"),
    include_api: bool = typer.Option(True, "--api/--no-api", help="Include API documentation"),
    include_examples: bool = typer.Option(True, "--examples/--no-examples", help="Include code examples"),
    include_setup: bool = typer.Option(False, "--setup", help="Include setup/installation docs"),
    format_type: str = typer.Option("markdown", "--format", help="Documentation format (markdown, rst, html)"),
) -> None:
    """Generate comprehensive project documentation."""

    source_path = Path(source_dir).resolve()
    output_path = Path(output_dir).resolve()

    if not source_path.exists():
        console.print(f"[red]Source directory '{source_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print(f"[blue]Generating documentation for {source_path}[/blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Create output directory
        task = progress.add_task("Creating documentation structure...", total=None)
        output_path.mkdir(parents=True, exist_ok=True)

        # Generate API documentation
        if include_api:
            task = progress.add_task("Generating API documentation...", total=None)
            _generate_api_docs(source_path, output_path, format_type)

        # Generate setup documentation
        if include_setup:
            task = progress.add_task("Generating setup documentation...", total=None)
            _generate_setup_docs(source_path, output_path, format_type)

        # Generate examples
        if include_examples:
            task = progress.add_task("Generating code examples...", total=None)
            _generate_examples_docs(source_path, output_path, format_type)

        # Generate index
        task = progress.add_task("Creating documentation index...", total=None)
        _generate_index(output_path, format_type, include_api, include_examples, include_setup)

    console.print(Panel(
        f"[green]✅ Documentation generated successfully![/green]\n\n"
        f"[bold]Output directory:[/bold] {output_path}\n"
        f"[bold]Format:[/bold] {format_type}\n"
        f"[bold]Components:[/bold] " + ", ".join([
            "API" if include_api else "",
            "Examples" if include_examples else "",
            "Setup" if include_setup else ""
        ]).strip(", "),
        title="Documentation Generated",
        border_style="green"
    ))


@docs_app.command()
def api(
    source_dir: str = typer.Argument(".", help="Source directory"),
    output_file: str = typer.Option("api.md", "--output", "-o", help="Output file"),
    include_private: bool = typer.Option(False, "--private", help="Include private methods"),
    include_tests: bool = typer.Option(False, "--tests", help="Include test files"),
) -> None:
    """Generate API reference documentation from source code."""

    source_path = Path(source_dir).resolve()
    output_path = Path(output_file)

    if not source_path.exists():
        console.print(f"[red]Source directory '{source_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print("[blue]Scanning source code for API documentation...[/blue]")

    api_docs = _extract_api_documentation(source_path, include_private, include_tests)

    # Write API documentation
    with open(output_path, 'w') as f:
        f.write("# API Reference\n\n")
        f.write("Auto-generated API documentation from source code.\n\n")

        for module_name, module_doc in api_docs.items():
            f.write(f"## {module_name}\n\n")
            if module_doc['docstring']:
                f.write(f"{module_doc['docstring']}\n\n")

            # Classes
            for class_name, class_info in module_doc['classes'].items():
                f.write(f"### {class_name}\n\n")
                if class_info['docstring']:
                    f.write(f"{class_info['docstring']}\n\n")

                # Methods
                for method_name, method_info in class_info['methods'].items():
                    f.write(f"#### {method_name}\n\n")
                    f.write(f"```python\n{method_info['signature']}\n```\n\n")
                    if method_info['docstring']:
                        f.write(f"{method_info['docstring']}\n\n")

            # Functions
            for func_name, func_info in module_doc['functions'].items():
                f.write(f"### {func_name}\n\n")
                f.write(f"```python\n{func_info['signature']}\n```\n\n")
                if func_info['docstring']:
                    f.write(f"{func_info['docstring']}\n\n")

    console.print(f"[green]✅ API documentation generated: {output_path}[/green]")


@docs_app.command()
def serve(
    docs_dir: str = typer.Argument("docs", help="Documentation directory"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to serve on"),
    host: str = typer.Option("localhost", "--host", help="Host to serve on"),
    watch: bool = typer.Option(True, "--watch/--no-watch", help="Watch for changes and auto-reload"),
) -> None:
    """Serve documentation locally for development."""

    docs_path = Path(docs_dir).resolve()

    if not docs_path.exists():
        console.print(f"[red]Documentation directory '{docs_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print(f"[blue]Serving documentation from {docs_path}[/blue]")
    console.print(f"[blue]Available at: http://{host}:{port}[/blue]")

    try:
        if watch:
            # Use mkdocs serve if available
            try:
                subprocess.run([
                    "mkdocs", "serve", "--dev-addr", f"{host}:{port}"
                ], cwd=docs_path, check=True)
            except FileNotFoundError:
                # Fallback to simple HTTP server
                subprocess.run([
                    "python", "-m", "http.server", str(port), "--directory", str(docs_path)
                ], check=True)
        else:
            subprocess.run([
                "python", "-m", "http.server", str(port), "--directory", str(docs_path)
            ], check=True)

    except KeyboardInterrupt:
        console.print("\n[yellow]Documentation server stopped[/yellow]")
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Error serving documentation: {e}[/red]")
        raise typer.Exit(1)


@docs_app.command()
def update(
    docs_dir: str = typer.Argument("docs", help="Documentation directory"),
    source_dir: str = typer.Option(".", "--source", help="Source directory"),
    auto_commit: bool = typer.Option(False, "--commit", help="Auto-commit changes"),
) -> None:
    """Update existing documentation with latest changes."""

    docs_path = Path(docs_dir).resolve()
    source_path = Path(source_dir).resolve()

    if not docs_path.exists():
        console.print(f"[red]Documentation directory '{docs_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print("[blue]Updating documentation...[/blue]")

    # Re-generate API docs if they exist
    if (docs_path / "api.md").exists():
        console.print("Updating API documentation...")
        _generate_api_docs(source_path, docs_path, "markdown")

    # Update README if it exists
    if (source_path / "README.md").exists() and (docs_path / "README.md").exists():
        console.print("Syncing README...")
        import shutil
        shutil.copy(source_path / "README.md", docs_path / "README.md")

    if auto_commit:
        try:
            subprocess.run(["git", "add", str(docs_path)], check=True)
            subprocess.run(["git", "commit", "-m", "docs: Update documentation"], check=True)
            console.print("[green]✅ Documentation updated and committed[/green]")
        except subprocess.CalledProcessError:
            console.print("[yellow]Warning: Failed to commit documentation changes[/yellow]")
    else:
        console.print("[green]✅ Documentation updated[/green]")


def _generate_api_docs(source_path: Path, output_path: Path, format_type: str) -> None:
    """Generate API documentation from source code."""

    api_docs = _extract_api_documentation(source_path, False, False)

    if format_type == "markdown":
        api_file = output_path / "api.md"
        with open(api_file, 'w') as f:
            f.write("# API Reference\n\n")
            for module_name, module_doc in api_docs.items():
                f.write(f"## {module_name}\n\n")
                if module_doc['docstring']:
                    f.write(f"{module_doc['docstring']}\n\n")


def _generate_setup_docs(source_path: Path, output_path: Path, format_type: str) -> None:
    """Generate setup/installation documentation."""

    setup_content = """# Setup Guide

## Installation

### Prerequisites
- Python 3.9+
- Git

### Quick Install

```bash
# Clone the repository
git clone <repository-url>
cd <project-name>

# Setup development environment
dx-tools setup-env

# Install dependencies
pip install -e .
```

### Development Setup

```bash
# Setup with all development tools
dx-tools setup-env --with-docker --with-database

# Install pre-commit hooks
dx-tools setup hooks --strict
```

## Configuration

Create a `.env` file with your configuration:

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost/db

# API Keys
SECRET_KEY=your-secret-key
```

## Verification

Run the test suite to verify installation:

```bash
dx-tools check --fix
```
"""

    setup_file = output_path / "setup.md"
    setup_file.write_text(setup_content)


def _generate_examples_docs(source_path: Path, output_path: Path, format_type: str) -> None:
    """Generate code examples documentation."""

    examples_content = """# Code Examples

## Basic Usage

```python
from your_project import MainClass

# Initialize
client = MainClass()

# Basic operation
result = client.do_something()
print(result)
```

## Advanced Usage

```python
# With configuration
client = MainClass(
    config={"setting": "value"}
)

# Async operations
import asyncio

async def main():
    result = await client.async_operation()
    return result

# Run async
result = asyncio.run(main())
```

## Error Handling

```python
from your_project import MainClass, CustomError

try:
    client = MainClass()
    result = client.risky_operation()
except CustomError as e:
    print(f"Custom error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```
"""

    examples_file = output_path / "examples.md"
    examples_file.write_text(examples_content)


def _generate_index(output_path: Path, format_type: str, include_api: bool, include_examples: bool, include_setup: bool) -> None:
    """Generate documentation index."""

    index_content = """# Documentation

Welcome to the project documentation!

## Contents

"""

    if include_setup:
        index_content += "- [Setup Guide](setup.md) - Installation and configuration\n"

    if include_api:
        index_content += "- [API Reference](api.md) - Complete API documentation\n"

    if include_examples:
        index_content += "- [Code Examples](examples.md) - Usage examples and patterns\n"

    index_content += """
## Quick Start

1. Follow the [Setup Guide](setup.md) to install and configure
2. Check out [Code Examples](examples.md) for usage patterns
3. Refer to [API Reference](api.md) for detailed method documentation

## Support

- Report issues on GitHub
- Check FAQ for common questions
- Join our community discussions
"""

    index_file = output_path / "index.md"
    index_file.write_text(index_content)


def _extract_api_documentation(source_path: Path, include_private: bool = False, include_tests: bool = False) -> Dict[str, Any]:
    """Extract API documentation from Python source files."""

    api_docs = {}

    for py_file in source_path.rglob("*.py"):
        if not include_tests and "test" in str(py_file):
            continue

        if py_file.name.startswith("_") and not include_private:
            continue

        try:
            with open(py_file, 'r') as f:
                content = f.read()

            tree = ast.parse(content)
            module_name = str(py_file.relative_to(source_path)).replace("/", ".").replace(".py", "")

            module_doc = {
                'docstring': ast.get_docstring(tree),
                'classes': {},
                'functions': {}
            }

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_info = {
                        'docstring': ast.get_docstring(node),
                        'methods': {}
                    }

                    for method in node.body:
                        if isinstance(method, ast.FunctionDef):
                            if not include_private and method.name.startswith("_"):
                                continue

                            method_info = {
                                'docstring': ast.get_docstring(method),
                                'signature': f"def {method.name}(...)"  # Simplified signature
                            }
                            class_info['methods'][method.name] = method_info

                    module_doc['classes'][node.name] = class_info

                elif isinstance(node, ast.FunctionDef):
                    if not include_private and node.name.startswith("_"):
                        continue

                    func_info = {
                        'docstring': ast.get_docstring(node),
                        'signature': f"def {node.name}(...)"  # Simplified signature
                    }
                    module_doc['functions'][node.name] = func_info

            if module_doc['classes'] or module_doc['functions'] or module_doc['docstring']:
                api_docs[module_name] = module_doc

        except Exception as e:
            console.print(f"[yellow]Warning: Could not parse {py_file}: {e}[/yellow]")

    return api_docs


if __name__ == "__main__":
    docs_app()