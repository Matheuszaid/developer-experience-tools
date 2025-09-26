"""
Performance monitoring and profiling commands.
"""
import asyncio
import json
import psutil
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.live import Live
from rich.layout import Layout
from rich.text import Text

console = Console()
monitor_app = typer.Typer(help="Performance monitoring and profiling tools")


@dataclass
class SystemMetrics:
    """System performance metrics."""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    memory_used: float
    memory_total: float
    disk_usage: Dict[str, float]
    network_io: Dict[str, int]
    process_count: int
    load_average: Tuple[float, float, float]


@dataclass
class ApplicationMetrics:
    """Application-specific performance metrics."""
    timestamp: str
    process_id: int
    cpu_percent: float
    memory_mb: float
    memory_percent: float
    open_files: int
    threads: int
    connections: int
    response_times: List[float]
    error_count: int


@dataclass
class DatabaseMetrics:
    """Database performance metrics."""
    timestamp: str
    active_connections: int
    slow_queries: int
    query_cache_hit_rate: float
    lock_wait_time: float
    disk_reads: int
    disk_writes: int


class PerformanceMonitor:
    """Real-time performance monitoring system."""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.is_monitoring = False
        self.metrics_history = []

    async def start_monitoring(
        self,
        interval: float = 1.0,
        duration: Optional[int] = None,
        include_processes: List[str] = None
    ):
        """Start real-time performance monitoring."""
        self.is_monitoring = True
        start_time = time.time()

        console.print("[green]Starting performance monitoring...[/green]")

        with Live(self._create_dashboard(), refresh_per_second=2) as live:
            while self.is_monitoring:
                if duration and (time.time() - start_time) > duration:
                    break

                # Collect system metrics
                system_metrics = self._collect_system_metrics()
                self.metrics_history.append(system_metrics)

                # Collect application metrics if processes specified
                app_metrics = []
                if include_processes:
                    for process_name in include_processes:
                        metrics = self._collect_application_metrics(process_name)
                        if metrics:
                            app_metrics.append(metrics)

                # Update dashboard
                live.update(self._create_dashboard(system_metrics, app_metrics))

                await asyncio.sleep(interval)

        self._save_metrics_report()
        console.print("[green]Monitoring completed. Report saved.[/green]")

    def _collect_system_metrics(self) -> SystemMetrics:
        """Collect system-level performance metrics."""
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)

        # Memory usage
        memory = psutil.virtual_memory()

        # Disk usage
        disk_usage = {}
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_usage[partition.mountpoint] = {
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': (usage.used / usage.total) * 100
                }
            except PermissionError:
                continue

        # Network I/O
        network_io = psutil.net_io_counters()._asdict()

        # Process count
        process_count = len(psutil.pids())

        # Load average (Unix-like systems)
        try:
            load_avg = psutil.getloadavg()
        except AttributeError:
            load_avg = (0.0, 0.0, 0.0)

        return SystemMetrics(
            timestamp=datetime.now().isoformat(),
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_used=memory.used / (1024**3),  # GB
            memory_total=memory.total / (1024**3),  # GB
            disk_usage=disk_usage,
            network_io=network_io,
            process_count=process_count,
            load_average=load_avg
        )

    def _collect_application_metrics(self, process_name: str) -> Optional[ApplicationMetrics]:
        """Collect application-specific metrics."""
        try:
            # Find process by name
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                if process_name.lower() in proc.info['name'].lower():
                    process = psutil.Process(proc.info['pid'])

                    # Get detailed metrics
                    cpu_percent = process.cpu_percent()
                    memory_info = process.memory_info()
                    memory_percent = process.memory_percent()

                    # Network connections
                    try:
                        connections = len(process.connections())
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        connections = 0

                    # Open files
                    try:
                        open_files = len(process.open_files())
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        open_files = 0

                    # Thread count
                    try:
                        threads = process.num_threads()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        threads = 0

                    return ApplicationMetrics(
                        timestamp=datetime.now().isoformat(),
                        process_id=proc.info['pid'],
                        cpu_percent=cpu_percent,
                        memory_mb=memory_info.rss / (1024**2),  # MB
                        memory_percent=memory_percent,
                        open_files=open_files,
                        threads=threads,
                        connections=connections,
                        response_times=[],  # Would be populated by application instrumentation
                        error_count=0  # Would be populated by log analysis
                    )

        except Exception as e:
            console.print(f"[red]Error collecting metrics for {process_name}: {e}[/red]")

        return None

    def _create_dashboard(
        self,
        system_metrics: Optional[SystemMetrics] = None,
        app_metrics: List[ApplicationMetrics] = None
    ) -> Layout:
        """Create real-time dashboard layout."""
        layout = Layout()

        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=3)
        )

        layout["body"].split_row(
            Layout(name="system"),
            Layout(name="applications")
        )

        # Header
        header_text = Text("🔍 Performance Monitor Dashboard", style="bold blue")
        layout["header"].update(Panel(header_text, title="DX Tools Monitor"))

        # System metrics
        if system_metrics:
            system_table = self._create_system_table(system_metrics)
            layout["system"].update(Panel(system_table, title="System Metrics"))
        else:
            layout["system"].update(Panel("Collecting system metrics...", title="System Metrics"))

        # Application metrics
        if app_metrics:
            app_table = self._create_app_table(app_metrics)
            layout["applications"].update(Panel(app_table, title="Application Metrics"))
        else:
            layout["applications"].update(Panel("No applications monitored", title="Application Metrics"))

        # Footer
        footer_text = f"Monitoring since: {datetime.now().strftime('%H:%M:%S')} | Press Ctrl+C to stop"
        layout["footer"].update(Panel(footer_text, style="dim"))

        return layout

    def _create_system_table(self, metrics: SystemMetrics) -> Table:
        """Create system metrics table."""
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_column("Status", justify="center")

        # CPU
        cpu_status = "🔴" if metrics.cpu_percent > 80 else "🟡" if metrics.cpu_percent > 60 else "🟢"
        table.add_row("CPU Usage", f"{metrics.cpu_percent:.1f}%", cpu_status)

        # Memory
        mem_status = "🔴" if metrics.memory_percent > 80 else "🟡" if metrics.memory_percent > 60 else "🟢"
        table.add_row("Memory Usage", f"{metrics.memory_percent:.1f}% ({metrics.memory_used:.1f}GB)", mem_status)

        # Load Average
        load_status = "🔴" if metrics.load_average[0] > 2 else "🟡" if metrics.load_average[0] > 1 else "🟢"
        table.add_row("Load Average", f"{metrics.load_average[0]:.2f}", load_status)

        # Process Count
        table.add_row("Processes", str(metrics.process_count), "ℹ️")

        return table

    def _create_app_table(self, app_metrics: List[ApplicationMetrics]) -> Table:
        """Create application metrics table."""
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("PID", justify="right")
        table.add_column("CPU %", justify="right")
        table.add_column("Memory (MB)", justify="right")
        table.add_column("Threads", justify="right")
        table.add_column("Connections", justify="right")
        table.add_column("Status", justify="center")

        for metrics in app_metrics:
            status = "🔴" if metrics.cpu_percent > 50 or metrics.memory_percent > 50 else "🟢"
            table.add_row(
                str(metrics.process_id),
                f"{metrics.cpu_percent:.1f}",
                f"{metrics.memory_mb:.1f}",
                str(metrics.threads),
                str(metrics.connections),
                status
            )

        return table

    def _save_metrics_report(self):
        """Save collected metrics to report file."""
        report_file = self.output_dir / f"performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        report_data = {
            "monitoring_session": {
                "start_time": self.metrics_history[0].timestamp if self.metrics_history else None,
                "end_time": self.metrics_history[-1].timestamp if self.metrics_history else None,
                "duration_seconds": len(self.metrics_history),
                "sample_count": len(self.metrics_history)
            },
            "system_metrics": [asdict(m) for m in self.metrics_history],
            "summary": self._calculate_summary_stats()
        }

        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2)

        console.print(f"[green]Report saved to: {report_file}[/green]")

    def _calculate_summary_stats(self) -> Dict[str, Any]:
        """Calculate summary statistics from collected metrics."""
        if not self.metrics_history:
            return {}

        cpu_values = [m.cpu_percent for m in self.metrics_history]
        memory_values = [m.memory_percent for m in self.metrics_history]

        return {
            "cpu": {
                "avg": sum(cpu_values) / len(cpu_values),
                "max": max(cpu_values),
                "min": min(cpu_values)
            },
            "memory": {
                "avg": sum(memory_values) / len(memory_values),
                "max": max(memory_values),
                "min": min(memory_values)
            },
            "peak_load": max(m.load_average[0] for m in self.metrics_history),
            "total_samples": len(self.metrics_history)
        }


class CodeProfiler:
    """Code profiling tools for performance optimization."""

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def profile_python_script(
        self,
        script_path: str,
        output_format: str = "html",
        sort_by: str = "cumulative"
    ) -> str:
        """Profile a Python script and generate report."""
        import cProfile
        import pstats
        from pstats import SortKey

        console.print(f"[blue]Profiling Python script: {script_path}[/blue]")

        # Run profiler
        profiler = cProfile.Profile()
        profiler.enable()

        try:
            # Execute the script
            with open(script_path, 'r') as f:
                script_code = f.read()
            exec(compile(script_code, script_path, 'exec'))
        except Exception as e:
            console.print(f"[red]Error executing script: {e}[/red]")
            return ""
        finally:
            profiler.disable()

        # Generate report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        if output_format == "html":
            report_file = self.output_dir / f"profile_report_{timestamp}.html"
            self._generate_html_profile_report(profiler, report_file, sort_by)
        else:
            report_file = self.output_dir / f"profile_report_{timestamp}.txt"
            self._generate_text_profile_report(profiler, report_file, sort_by)

        console.print(f"[green]Profile report saved to: {report_file}[/green]")
        return str(report_file)

    def _generate_html_profile_report(self, profiler, output_file: Path, sort_by: str):
        """Generate HTML profile report."""
        import io
        import pstats

        # Get stats
        stats = pstats.Stats(profiler)
        stats.sort_stats(sort_by)

        # Capture text output
        s = io.StringIO()
        stats.print_stats()
        profile_text = s.getvalue()

        # Create HTML report
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Python Profile Report</title>
    <style>
        body {{ font-family: monospace; margin: 20px; }}
        .header {{ background: #f0f0f0; padding: 10px; border-radius: 5px; }}
        .stats {{ white-space: pre-wrap; font-size: 12px; }}
        .summary {{ background: #e8f4fd; padding: 15px; margin: 10px 0; border-radius: 5px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Python Profile Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Sort by: {sort_by}</p>
    </div>

    <div class="summary">
        <h3>Quick Summary</h3>
        <p>This profile report shows function call statistics sorted by {sort_by} time.</p>
        <p>Focus on functions with high cumulative time and call counts for optimization opportunities.</p>
    </div>

    <div class="stats">
{profile_text}
    </div>
</body>
</html>
        """

        with open(output_file, 'w') as f:
            f.write(html_content)

    def _generate_text_profile_report(self, profiler, output_file: Path, sort_by: str):
        """Generate text profile report."""
        import pstats

        with open(output_file, 'w') as f:
            stats = pstats.Stats(profiler, stream=f)
            stats.sort_stats(sort_by)
            stats.print_stats()


# CLI Commands

@monitor_app.command()
def system(
    duration: int = typer.Option(60, "--duration", "-d", help="Monitoring duration in seconds"),
    interval: float = typer.Option(1.0, "--interval", "-i", help="Sampling interval in seconds"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory for reports"),
    processes: Optional[List[str]] = typer.Option(None, "--process", "-p", help="Process names to monitor")
) -> None:
    """Monitor system performance in real-time."""

    output_path = Path(output_dir)
    monitor = PerformanceMonitor(output_path)

    try:
        asyncio.run(monitor.start_monitoring(
            interval=interval,
            duration=duration,
            include_processes=processes or []
        ))
    except KeyboardInterrupt:
        console.print("\n[yellow]Monitoring stopped by user.[/yellow]")
        monitor.is_monitoring = False


@monitor_app.command()
def profile(
    script: str = typer.Argument(..., help="Python script to profile"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory"),
    format: str = typer.Option("html", "--format", "-f", help="Report format (html, text)"),
    sort_by: str = typer.Option("cumulative", "--sort", "-s", help="Sort results by (cumulative, time, calls)")
) -> None:
    """Profile Python script performance."""

    script_path = Path(script)
    if not script_path.exists():
        console.print(f"[red]Script not found: {script_path}[/red]")
        raise typer.Exit(1)

    output_path = Path(output_dir)
    profiler = CodeProfiler(output_path)

    report_file = profiler.profile_python_script(
        str(script_path),
        output_format=format,
        sort_by=sort_by
    )

    if report_file:
        console.print(f"[green]✅ Profile report generated successfully![/green]")


@monitor_app.command()
def database(
    connection_string: str = typer.Option(..., "--db", help="Database connection string"),
    duration: int = typer.Option(300, "--duration", "-d", help="Monitoring duration in seconds"),
    interval: int = typer.Option(10, "--interval", "-i", help="Sampling interval in seconds"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory")
) -> None:
    """Monitor database performance metrics."""

    console.print("[blue]Database monitoring not yet implemented.[/blue]")
    console.print("This would monitor:")
    console.print("- Active connections")
    console.print("- Slow query log")
    console.print("- Query cache hit rate")
    console.print("- Lock wait times")
    console.print("- I/O statistics")


@monitor_app.command()
def benchmark(
    command: str = typer.Argument(..., help="Command to benchmark"),
    runs: int = typer.Option(10, "--runs", "-r", help="Number of runs"),
    warmup: int = typer.Option(3, "--warmup", "-w", help="Number of warmup runs"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory")
) -> None:
    """Benchmark command performance."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    console.print(f"[blue]Benchmarking command: {command}[/blue]")
    console.print(f"Warmup runs: {warmup}, Test runs: {runs}")

    # Warmup runs
    console.print("[yellow]Running warmup...[/yellow]")
    for i in range(warmup):
        subprocess.run(command, shell=True, capture_output=True)

    # Benchmark runs
    execution_times = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console
    ) as progress:
        task = progress.add_task("Running benchmark...", total=runs)

        for i in range(runs):
            start_time = time.time()
            result = subprocess.run(command, shell=True, capture_output=True)
            end_time = time.time()

            execution_time = end_time - start_time
            execution_times.append(execution_time)

            progress.update(task, advance=1)

    # Calculate statistics
    avg_time = sum(execution_times) / len(execution_times)
    min_time = min(execution_times)
    max_time = max(execution_times)
    std_dev = (sum((x - avg_time) ** 2 for x in execution_times) / len(execution_times)) ** 0.5

    # Display results
    results_table = Table(title="Benchmark Results")
    results_table.add_column("Metric", style="cyan")
    results_table.add_column("Value", justify="right")

    results_table.add_row("Average Time", f"{avg_time:.4f}s")
    results_table.add_row("Min Time", f"{min_time:.4f}s")
    results_table.add_row("Max Time", f"{max_time:.4f}s")
    results_table.add_row("Std Deviation", f"{std_dev:.4f}s")
    results_table.add_row("Total Runs", str(runs))

    console.print(results_table)

    # Save detailed results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = output_path / f"benchmark_report_{timestamp}.json"

    benchmark_data = {
        "command": command,
        "timestamp": datetime.now().isoformat(),
        "configuration": {
            "runs": runs,
            "warmup": warmup
        },
        "results": {
            "execution_times": execution_times,
            "statistics": {
                "average": avg_time,
                "minimum": min_time,
                "maximum": max_time,
                "std_deviation": std_dev
            }
        }
    }

    with open(report_file, 'w') as f:
        json.dump(benchmark_data, f, indent=2)

    console.print(f"[green]Detailed results saved to: {report_file}[/green]")


@monitor_app.command()
def analyze_logs(
    log_file: str = typer.Argument(..., help="Log file to analyze"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory"),
    error_threshold: int = typer.Option(100, "--threshold", "-t", help="Error count threshold")
) -> None:
    """Analyze application logs for performance issues."""

    log_path = Path(log_file)
    if not log_path.exists():
        console.print(f"[red]Log file not found: {log_path}[/red]")
        raise typer.Exit(1)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    console.print(f"[blue]Analyzing log file: {log_path}[/blue]")

    # Basic log analysis
    error_patterns = ['ERROR', 'CRITICAL', 'FATAL', 'Exception', 'Traceback']
    warning_patterns = ['WARNING', 'WARN']
    performance_patterns = ['slow', 'timeout', 'performance', 'latency']

    error_count = 0
    warning_count = 0
    performance_issues = 0
    total_lines = 0

    errors_by_type = {}
    performance_issues_list = []

    with open(log_path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            total_lines += 1

            # Check for errors
            for pattern in error_patterns:
                if pattern.lower() in line.lower():
                    error_count += 1
                    error_type = pattern
                    errors_by_type[error_type] = errors_by_type.get(error_type, 0) + 1
                    break

            # Check for warnings
            for pattern in warning_patterns:
                if pattern.lower() in line.lower():
                    warning_count += 1
                    break

            # Check for performance issues
            for pattern in performance_patterns:
                if pattern.lower() in line.lower():
                    performance_issues += 1
                    performance_issues_list.append({
                        'line': line_num,
                        'content': line.strip()
                    })
                    break

    # Create analysis report
    analysis_table = Table(title="Log Analysis Report")
    analysis_table.add_column("Metric", style="cyan")
    analysis_table.add_column("Count", justify="right")
    analysis_table.add_column("Status", justify="center")

    analysis_table.add_row("Total Lines", str(total_lines), "ℹ️")
    analysis_table.add_row(
        "Errors",
        str(error_count),
        "🔴" if error_count > error_threshold else "🟡" if error_count > 0 else "🟢"
    )
    analysis_table.add_row(
        "Warnings",
        str(warning_count),
        "🟡" if warning_count > 0 else "🟢"
    )
    analysis_table.add_row(
        "Performance Issues",
        str(performance_issues),
        "🔴" if performance_issues > 10 else "🟡" if performance_issues > 0 else "🟢"
    )

    console.print(analysis_table)

    # Show top errors
    if errors_by_type:
        console.print("\n[bold]Top Error Types:[/bold]")
        for error_type, count in sorted(errors_by_type.items(), key=lambda x: x[1], reverse=True)[:5]:
            console.print(f"  {error_type}: {count}")

    # Save detailed analysis
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = output_path / f"log_analysis_{timestamp}.json"

    analysis_data = {
        "log_file": str(log_path),
        "analysis_timestamp": datetime.now().isoformat(),
        "summary": {
            "total_lines": total_lines,
            "error_count": error_count,
            "warning_count": warning_count,
            "performance_issues": performance_issues
        },
        "errors_by_type": errors_by_type,
        "performance_issues": performance_issues_list[:20],  # Top 20 issues
        "recommendations": []
    }

    # Add recommendations
    if error_count > error_threshold:
        analysis_data["recommendations"].append(
            f"High error count detected ({error_count}). Investigate error patterns immediately."
        )

    if performance_issues > 10:
        analysis_data["recommendations"].append(
            f"Multiple performance issues detected ({performance_issues}). Review application performance."
        )

    with open(report_file, 'w') as f:
        json.dump(analysis_data, f, indent=2)

    console.print(f"[green]Analysis report saved to: {report_file}[/green]")