"""
Code quality and linting automation commands.
"""
import subprocess
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.table import Table

console = Console()
check_app = typer.Typer(help="Run code quality checks")


@check_app.command()
def all(
    target_dir: str = typer.Argument(".", help="Directory to check"),
    fix: bool = typer.Option(False, "--fix", help="Automatically fix issues where possible"),
    strict: bool = typer.Option(False, "--strict", help="Use strict checking rules"),
    output_format: str = typer.Option("rich", "--format", help="Output format (rich, json, junit)"),
    fail_fast: bool = typer.Option(False, "--fail-fast", help="Stop on first failure"),
) -> None:
    """Run all code quality checks."""

    target_path = Path(target_dir).resolve()

    if not target_path.exists():
        console.print(f"[red]Directory '{target_path}' does not exist[/red]")
        raise typer.Exit(1)

    console.print(f"[blue]Running code quality checks on {target_path}[/blue]")

    checks = [
        ("Format Check", lambda: _run_black_check(target_path, fix)),
        ("Import Sorting", lambda: _run_isort_check(target_path, fix)),
        ("Linting", lambda: _run_ruff_check(target_path, fix)),
        ("Type Checking", lambda: _run_mypy_check(target_path, strict)),
        ("Security Scan", lambda: _run_bandit_check(target_path)),
        ("Dependency Check", lambda: _run_safety_check(target_path)),
    ]

    results = {}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        for check_name, check_func in checks:
            task = progress.add_task(f"Running {check_name}...", total=None)

            try:
                result = check_func()
                results[check_name] = result

                if not result["success"] and fail_fast:
                    break

            except Exception as e:
                results[check_name] = {"success": False, "error": str(e)}
                if fail_fast:
                    break

    # Display results
    _display_results(results, output_format)

    # Exit with error code if any checks failed
    if not all(result["success"] for result in results.values()):
        raise typer.Exit(1)


@check_app.command()
def format(
    target_dir: str = typer.Argument(".", help="Directory to format"),
    check_only: bool = typer.Option(False, "--check", help="Check formatting without making changes"),
    line_length: int = typer.Option(88, "--line-length", help="Maximum line length"),
) -> None:
    """Format code with Black."""

    target_path = Path(target_dir).resolve()
    result = _run_black_check(target_path, not check_only, line_length)

    if result["success"]:
        console.print("[green]✅ Code formatting check passed![/green]")
    else:
        console.print(f"[red]❌ Code formatting issues found[/red]")
        if result.get("output"):
            console.print(result["output"])


@check_app.command()
def lint(
    target_dir: str = typer.Argument(".", help="Directory to lint"),
    fix: bool = typer.Option(False, "--fix", help="Automatically fix issues"),
    config: Optional[str] = typer.Option(None, "--config", help="Path to configuration file"),
) -> None:
    """Run linting with Ruff."""

    target_path = Path(target_dir).resolve()
    result = _run_ruff_check(target_path, fix, config)

    if result["success"]:
        console.print("[green]✅ Linting check passed![/green]")
    else:
        console.print(f"[red]❌ Linting issues found[/red]")
        if result.get("output"):
            console.print(result["output"])


@check_app.command()
def types(
    target_dir: str = typer.Argument(".", help="Directory to type check"),
    strict: bool = typer.Option(False, "--strict", help="Use strict type checking"),
    config: Optional[str] = typer.Option(None, "--config", help="Path to mypy configuration file"),
) -> None:
    """Run type checking with MyPy."""

    target_path = Path(target_dir).resolve()
    result = _run_mypy_check(target_path, strict, config)

    if result["success"]:
        console.print("[green]✅ Type checking passed![/green]")
    else:
        console.print(f"[red]❌ Type checking issues found[/red]")
        if result.get("output"):
            console.print(result["output"])


@check_app.command()
def security(
    target_dir: str = typer.Argument(".", help="Directory to scan"),
    output_format: str = typer.Option("screen", "--format", help="Output format (screen, json, csv)"),
    severity: str = typer.Option("medium", "--severity", help="Minimum severity level"),
) -> None:
    """Run security scanning with Bandit."""

    target_path = Path(target_dir).resolve()
    result = _run_bandit_check(target_path, output_format, severity)

    if result["success"]:
        console.print("[green]✅ Security scan passed![/green]")
    else:
        console.print(f"[red]❌ Security issues found[/red]")
        if result.get("output"):
            console.print(result["output"])


@check_app.command()
def dependencies(
    requirements_file: str = typer.Option("requirements.txt", "--file", help="Requirements file to check"),
    output_format: str = typer.Option("screen", "--format", help="Output format (screen, json)"),
) -> None:
    """Check dependencies for security vulnerabilities with Safety."""

    requirements_path = Path(requirements_file)

    if not requirements_path.exists():
        console.print(f"[red]Requirements file '{requirements_path}' not found[/red]")
        raise typer.Exit(1)

    result = _run_safety_check(requirements_path.parent, str(requirements_path))

    if result["success"]:
        console.print("[green]✅ Dependency security check passed![/green]")
    else:
        console.print(f"[red]❌ Vulnerable dependencies found[/red]")
        if result.get("output"):
            console.print(result["output"])


def _run_black_check(target_path: Path, fix: bool = False, line_length: int = 88) -> Dict[str, Any]:
    """Run Black formatting check."""
    try:
        cmd = ["black"]
        if not fix:
            cmd.append("--check")
        cmd.extend(["--line-length", str(line_length), str(target_path)])

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr,
            "fixed": fix and result.returncode == 0
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "Black not installed. Run: pip install black"
        }


def _run_isort_check(target_path: Path, fix: bool = False) -> Dict[str, Any]:
    """Run isort import sorting check."""
    try:
        cmd = ["isort"]
        if not fix:
            cmd.append("--check-only")
        cmd.append(str(target_path))

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr,
            "fixed": fix and result.returncode == 0
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "isort not installed. Run: pip install isort"
        }


def _run_ruff_check(target_path: Path, fix: bool = False, config: Optional[str] = None) -> Dict[str, Any]:
    """Run Ruff linting check."""
    try:
        cmd = ["ruff", "check"]
        if fix:
            cmd.append("--fix")
        if config:
            cmd.extend(["--config", config])
        cmd.append(str(target_path))

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr,
            "fixed": fix and result.returncode == 0
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "Ruff not installed. Run: pip install ruff"
        }


def _run_mypy_check(target_path: Path, strict: bool = False, config: Optional[str] = None) -> Dict[str, Any]:
    """Run MyPy type checking."""
    try:
        cmd = ["mypy"]
        if strict:
            cmd.extend(["--strict"])
        if config:
            cmd.extend(["--config-file", config])
        cmd.append(str(target_path))

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "MyPy not installed. Run: pip install mypy"
        }


def _run_bandit_check(target_path: Path, output_format: str = "screen", severity: str = "medium") -> Dict[str, Any]:
    """Run Bandit security scanning."""
    try:
        cmd = ["bandit", "-r", str(target_path)]
        cmd.extend(["-f", output_format])
        cmd.extend(["-ll"])  # Low confidence, low severity minimum

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "Bandit not installed. Run: pip install bandit"
        }


def _run_safety_check(target_path: Path, requirements_file: Optional[str] = None) -> Dict[str, Any]:
    """Run Safety dependency vulnerability check."""
    try:
        cmd = ["safety", "check"]
        if requirements_file:
            cmd.extend(["-r", requirements_file])

        result = subprocess.run(
            cmd, capture_output=True, text=True, cwd=target_path
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout + result.stderr
        }

    except FileNotFoundError:
        return {
            "success": False,
            "error": "Safety not installed. Run: pip install safety"
        }


def _display_results(results: Dict[str, Dict[str, Any]], output_format: str) -> None:
    """Display check results in specified format."""

    if output_format == "rich":
        table = Table(title="Code Quality Check Results")
        table.add_column("Check", style="cyan", no_wrap=True)
        table.add_column("Status", style="magenta")
        table.add_column("Details", style="white")

        for check_name, result in results.items():
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            details = ""

            if not result["success"]:
                if "error" in result:
                    details = result["error"]
                elif "output" in result:
                    details = result["output"][:100] + "..." if len(result["output"]) > 100 else result["output"]

            table.add_row(check_name, status, details)

        console.print(table)

    elif output_format == "json":
        import json
        console.print(json.dumps(results, indent=2))

    # Summary
    total_checks = len(results)
    passed_checks = sum(1 for result in results.values() if result["success"])

    if passed_checks == total_checks:
        console.print(f"\n[green]✅ All {total_checks} checks passed![/green]")
    else:
        failed_checks = total_checks - passed_checks
        console.print(f"\n[red]❌ {failed_checks} of {total_checks} checks failed[/red]")


if __name__ == "__main__":
    check_app()