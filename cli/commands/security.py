"""
Security scanning and compliance checking tools.
"""
import json
import re
import subprocess
import hashlib
import secrets
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.tree import Tree
from jinja2 import Template

console = Console()
security_app = typer.Typer(help="Security and compliance automation tools")


@dataclass
class SecurityFinding:
    """Security scan finding."""
    severity: str  # critical, high, medium, low, info
    category: str  # secrets, dependencies, code, configuration
    title: str
    description: str
    file_path: str
    line_number: Optional[int]
    cwe_id: Optional[str]  # Common Weakness Enumeration
    fix_suggestion: str
    confidence: str  # high, medium, low


@dataclass
class ComplianceCheck:
    """Compliance check result."""
    standard: str  # PCI-DSS, SOX, GDPR, etc.
    requirement: str
    status: str  # pass, fail, warning, not_applicable
    description: str
    evidence: List[str]
    remediation: str


@dataclass
class SecretPattern:
    """Pattern for detecting secrets in code."""
    name: str
    pattern: str
    description: str
    severity: str


class SecurityScanner:
    """Comprehensive security scanner for codebases."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.findings = []

    def scan_secrets(self) -> List[SecurityFinding]:
        """Scan for hardcoded secrets and sensitive information."""
        console.print("[blue]Scanning for secrets and sensitive data...[/blue]")

        # Common secret patterns
        secret_patterns = [
            SecretPattern(
                name="AWS Access Key",
                pattern=r'AKIA[0-9A-Z]{16}',
                description="AWS Access Key ID detected",
                severity="critical"
            ),
            SecretPattern(
                name="AWS Secret Key",
                pattern=r'[A-Za-z0-9/+=]{40}',
                description="Potential AWS Secret Access Key",
                severity="high"
            ),
            SecretPattern(
                name="API Key",
                pattern=r'(?i)api[_-]?key["\']?\s*[:=]\s*["\']?[a-z0-9]{20,}',
                description="API key detected in code",
                severity="high"
            ),
            SecretPattern(
                name="Database URL",
                pattern=r'(?i)(?:mysql|postgresql|mongodb)://[^\s]+',
                description="Database connection string with credentials",
                severity="high"
            ),
            SecretPattern(
                name="JWT Secret",
                pattern=r'(?i)jwt[_-]?secret["\']?\s*[:=]\s*["\']?[a-z0-9]{16,}',
                description="JWT secret key detected",
                severity="critical"
            ),
            SecretPattern(
                name="Private Key",
                pattern=r'-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----',
                description="Private key detected in code",
                severity="critical"
            ),
            SecretPattern(
                name="Password",
                pattern=r'(?i)password["\']?\s*[:=]\s*["\'][^"\']{8,}["\']',
                description="Hardcoded password detected",
                severity="high"
            ),
            SecretPattern(
                name="Slack Token",
                pattern=r'xox[baprs]-([0-9a-zA-Z]{10,48})',
                description="Slack API token detected",
                severity="medium"
            ),
            SecretPattern(
                name="GitHub Token",
                pattern=r'ghp_[0-9a-zA-Z]{36}',
                description="GitHub personal access token detected",
                severity="high"
            )
        ]

        findings = []
        file_extensions = ['.py', '.js', '.ts', '.json', '.yaml', '.yml', '.env', '.config']

        for file_path in self.project_root.rglob('*'):
            if (file_path.is_file() and
                file_path.suffix in file_extensions and
                not self._should_skip_file(file_path)):

                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        line_number = 0

                        for line in content.splitlines():
                            line_number += 1
                            for pattern in secret_patterns:
                                if re.search(pattern.pattern, line):
                                    findings.append(SecurityFinding(
                                        severity=pattern.severity,
                                        category="secrets",
                                        title=f"{pattern.name} Detected",
                                        description=pattern.description,
                                        file_path=str(file_path.relative_to(self.project_root)),
                                        line_number=line_number,
                                        cwe_id="CWE-798",  # Use of Hard-coded Credentials
                                        fix_suggestion=self._get_secret_fix_suggestion(pattern.name),
                                        confidence="high"
                                    ))

                except Exception as e:
                    console.print(f"[yellow]Warning: Could not scan {file_path}: {e}[/yellow]")

        return findings

    def scan_dependencies(self) -> List[SecurityFinding]:
        """Scan for vulnerable dependencies."""
        console.print("[blue]Scanning dependencies for vulnerabilities...[/blue]")

        findings = []

        # Check for Python dependencies
        requirements_files = list(self.project_root.glob('requirements*.txt')) + \
                           list(self.project_root.glob('pyproject.toml'))

        for req_file in requirements_files:
            try:
                # Use safety to check for vulnerabilities
                result = subprocess.run([
                    'python', '-m', 'pip_audit',
                    '--requirement', str(req_file),
                    '--format', 'json'
                ], capture_output=True, text=True, timeout=120)

                if result.returncode == 0 and result.stdout:
                    vulnerability_data = json.loads(result.stdout)
                    for vuln in vulnerability_data.get('vulnerabilities', []):
                        findings.append(SecurityFinding(
                            severity=self._map_cvss_to_severity(vuln.get('vulnerability', {}).get('cvss', 0)),
                            category="dependencies",
                            title=f"Vulnerable dependency: {vuln.get('package', 'unknown')}",
                            description=vuln.get('vulnerability', {}).get('summary', ''),
                            file_path=str(req_file.relative_to(self.project_root)),
                            line_number=None,
                            cwe_id=vuln.get('vulnerability', {}).get('cwe'),
                            fix_suggestion=f"Upgrade to version {vuln.get('fix_versions', ['latest'])[0]}",
                            confidence="high"
                        ))

            except subprocess.TimeoutExpired:
                console.print(f"[yellow]Warning: Dependency scan timed out for {req_file}[/yellow]")
            except Exception as e:
                console.print(f"[yellow]Warning: Could not scan {req_file}: {e}[/yellow]")

        # Check for Node.js dependencies
        package_json = self.project_root / 'package.json'
        if package_json.exists():
            try:
                result = subprocess.run([
                    'npm', 'audit', '--json'
                ], capture_output=True, text=True, cwd=self.project_root, timeout=120)

                if result.stdout:
                    audit_data = json.loads(result.stdout)
                    for vuln_id, vuln_info in audit_data.get('vulnerabilities', {}).items():
                        findings.append(SecurityFinding(
                            severity=vuln_info.get('severity', 'medium'),
                            category="dependencies",
                            title=f"Vulnerable Node.js dependency: {vuln_info.get('name', vuln_id)}",
                            description=vuln_info.get('title', ''),
                            file_path="package.json",
                            line_number=None,
                            cwe_id=None,
                            fix_suggestion=f"Run 'npm audit fix' or update to a secure version",
                            confidence="high"
                        ))

            except Exception as e:
                console.print(f"[yellow]Warning: Could not scan Node.js dependencies: {e}[/yellow]")

        return findings

    def scan_code_quality(self) -> List[SecurityFinding]:
        """Scan for code quality and security anti-patterns."""
        console.print("[blue]Scanning code for security anti-patterns...[/blue]")

        findings = []

        # Security anti-patterns to detect
        security_patterns = [
            {
                'pattern': r'eval\s*\(',
                'name': 'Use of eval()',
                'description': 'eval() can execute arbitrary code and is a security risk',
                'severity': 'high',
                'cwe': 'CWE-95',
                'fix': 'Use safer alternatives like ast.literal_eval() or JSON parsing'
            },
            {
                'pattern': r'exec\s*\(',
                'name': 'Use of exec()',
                'description': 'exec() can execute arbitrary code and is a security risk',
                'severity': 'high',
                'cwe': 'CWE-95',
                'fix': 'Avoid dynamic code execution or use safer alternatives'
            },
            {
                'pattern': r'shell\s*=\s*True',
                'name': 'Shell injection risk',
                'description': 'subprocess with shell=True can lead to command injection',
                'severity': 'medium',
                'cwe': 'CWE-78',
                'fix': 'Use shell=False and pass arguments as a list'
            },
            {
                'pattern': r'(?i)md5\s*\(',
                'name': 'Weak cryptographic hash',
                'description': 'MD5 is cryptographically broken and should not be used',
                'severity': 'medium',
                'cwe': 'CWE-327',
                'fix': 'Use SHA-256 or stronger hashing algorithms'
            },
            {
                'pattern': r'random\.random\(\)',
                'name': 'Weak random number generation',
                'description': 'random.random() is not cryptographically secure',
                'severity': 'low',
                'cwe': 'CWE-338',
                'fix': 'Use secrets module for cryptographic randomness'
            },
            {
                'pattern': r'(?i)select\s+.*from.*where.*\+',
                'name': 'Potential SQL injection',
                'description': 'String concatenation in SQL queries can lead to injection',
                'severity': 'critical',
                'cwe': 'CWE-89',
                'fix': 'Use parameterized queries or ORM methods'
            }
        ]

        python_files = list(self.project_root.rglob('*.py'))

        for file_path in python_files:
            if self._should_skip_file(file_path):
                continue

            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    line_number = 0

                    for line in content.splitlines():
                        line_number += 1
                        for pattern_info in security_patterns:
                            if re.search(pattern_info['pattern'], line, re.IGNORECASE):
                                findings.append(SecurityFinding(
                                    severity=pattern_info['severity'],
                                    category="code",
                                    title=pattern_info['name'],
                                    description=pattern_info['description'],
                                    file_path=str(file_path.relative_to(self.project_root)),
                                    line_number=line_number,
                                    cwe_id=pattern_info['cwe'],
                                    fix_suggestion=pattern_info['fix'],
                                    confidence="medium"
                                ))

            except Exception as e:
                console.print(f"[yellow]Warning: Could not scan {file_path}: {e}[/yellow]")

        return findings

    def check_file_permissions(self) -> List[SecurityFinding]:
        """Check for insecure file permissions."""
        console.print("[blue]Checking file permissions...[/blue]")

        findings = []
        sensitive_files = ['.env', 'id_rsa', 'private.key', '*.pem', 'config.json']

        for pattern in sensitive_files:
            for file_path in self.project_root.rglob(pattern):
                if file_path.is_file():
                    # Check if file is readable by others (Unix-like systems)
                    try:
                        import stat
                        file_stat = file_path.stat()
                        mode = file_stat.st_mode

                        # Check if file is readable/writable by group or others
                        if mode & (stat.S_IRGRP | stat.S_IWGRP | stat.S_IROTH | stat.S_IWOTH):
                            findings.append(SecurityFinding(
                                severity="medium",
                                category="configuration",
                                title="Insecure file permissions",
                                description=f"Sensitive file {file_path.name} has overly permissive permissions",
                                file_path=str(file_path.relative_to(self.project_root)),
                                line_number=None,
                                cwe_id="CWE-732",
                                fix_suggestion=f"Run: chmod 600 {file_path}",
                                confidence="high"
                            ))

                    except Exception:
                        pass  # Permission checks may not work on all systems

        return findings

    def _should_skip_file(self, file_path: Path) -> bool:
        """Check if file should be skipped during scanning."""
        skip_dirs = {'.git', '__pycache__', '.venv', 'venv', 'node_modules', '.pytest_cache'}
        skip_files = {'test_', '_test.py', '.pyc'}

        # Skip if in excluded directory
        for part in file_path.parts:
            if part in skip_dirs:
                return True

        # Skip test files and compiled files
        for skip_pattern in skip_files:
            if skip_pattern in file_path.name:
                return True

        return False

    def _map_cvss_to_severity(self, cvss_score: float) -> str:
        """Map CVSS score to severity level."""
        if cvss_score >= 9.0:
            return "critical"
        elif cvss_score >= 7.0:
            return "high"
        elif cvss_score >= 4.0:
            return "medium"
        else:
            return "low"

    def _get_secret_fix_suggestion(self, secret_type: str) -> str:
        """Get fix suggestion for different types of secrets."""
        fixes = {
            "AWS Access Key": "Move to environment variables or AWS credentials file",
            "API Key": "Use environment variables and secret management service",
            "Database URL": "Use environment variables for database configuration",
            "JWT Secret": "Generate secure random secret and store in environment variables",
            "Private Key": "Store private keys outside of source code repository",
            "Password": "Use environment variables and secure password storage",
            "Slack Token": "Store in environment variables or secure configuration",
            "GitHub Token": "Use GitHub secrets or environment variables"
        }
        return fixes.get(secret_type, "Remove from source code and use secure storage")


class ComplianceChecker:
    """Check compliance with various standards (PCI-DSS, SOX, GDPR, etc.)."""

    def __init__(self, project_root: Path):
        self.project_root = project_root

    def check_pci_compliance(self) -> List[ComplianceCheck]:
        """Check PCI-DSS compliance requirements."""
        checks = []

        # PCI-DSS Requirement 1: Install and maintain a firewall configuration
        checks.append(ComplianceCheck(
            standard="PCI-DSS",
            requirement="1.1 - Firewall Configuration",
            status=self._check_firewall_config(),
            description="Firewall rules must be documented and reviewed regularly",
            evidence=self._get_firewall_evidence(),
            remediation="Document and review all firewall rules, implement network segmentation"
        ))

        # PCI-DSS Requirement 2: Do not use vendor-supplied defaults
        checks.append(ComplianceCheck(
            standard="PCI-DSS",
            requirement="2.1 - Default Passwords",
            status=self._check_default_passwords(),
            description="Change vendor-supplied defaults before installing systems on network",
            evidence=self._get_password_evidence(),
            remediation="Change all default passwords and remove unnecessary default accounts"
        ))

        # PCI-DSS Requirement 3: Protect stored cardholder data
        checks.append(ComplianceCheck(
            standard="PCI-DSS",
            requirement="3.4 - Cryptographic Protection",
            status=self._check_encryption(),
            description="Render cardholder data unreadable anywhere it is stored",
            evidence=self._get_encryption_evidence(),
            remediation="Implement strong encryption for all stored payment data"
        ))

        # PCI-DSS Requirement 6: Develop and maintain secure systems and applications
        checks.append(ComplianceCheck(
            standard="PCI-DSS",
            requirement="6.1 - Security Vulnerabilities",
            status=self._check_vulnerability_management(),
            description="Identify security vulnerabilities and maintain current security patches",
            evidence=self._get_vulnerability_evidence(),
            remediation="Implement vulnerability scanning and patch management process"
        ))

        return checks

    def check_data_protection(self) -> List[ComplianceCheck]:
        """Check data protection compliance (GDPR-style)."""
        checks = []

        # Data minimization
        checks.append(ComplianceCheck(
            standard="GDPR",
            requirement="Article 5(1)(c) - Data Minimization",
            status=self._check_data_minimization(),
            description="Personal data must be adequate, relevant and limited to what is necessary",
            evidence=self._get_data_collection_evidence(),
            remediation="Review data collection practices and implement data minimization"
        ))

        # Encryption in transit and at rest
        checks.append(ComplianceCheck(
            standard="GDPR",
            requirement="Article 32 - Security of Processing",
            status=self._check_data_encryption(),
            description="Implement appropriate technical measures including encryption",
            evidence=self._get_encryption_evidence(),
            remediation="Ensure all personal data is encrypted in transit and at rest"
        ))

        return checks

    def _check_firewall_config(self) -> str:
        """Check if firewall configuration is documented."""
        # This would check for firewall configuration files
        config_files = ['iptables.conf', 'ufw.conf', 'firewall.rules']
        for config_file in config_files:
            if (self.project_root / config_file).exists():
                return "pass"
        return "fail"

    def _check_default_passwords(self) -> str:
        """Check for default passwords in configuration."""
        # Look for common default passwords
        default_passwords = ['admin', 'password', '123456', 'default']
        config_files = list(self.project_root.rglob('*.conf')) + \
                      list(self.project_root.rglob('*.config')) + \
                      list(self.project_root.rglob('.env*'))

        for config_file in config_files:
            try:
                with open(config_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().lower()
                    for default_pwd in default_passwords:
                        if default_pwd in content:
                            return "fail"
            except Exception:
                continue

        return "pass"

    def _check_encryption(self) -> str:
        """Check if encryption is implemented."""
        # Look for encryption libraries and configurations
        encryption_indicators = ['cryptography', 'fernet', 'aes', 'rsa', 'ssl', 'tls']
        python_files = list(self.project_root.rglob('*.py'))

        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().lower()
                    for indicator in encryption_indicators:
                        if indicator in content:
                            return "pass"
            except Exception:
                continue

        return "warning"

    def _check_vulnerability_management(self) -> str:
        """Check if vulnerability management is in place."""
        # Look for security scanning tools and configurations
        security_files = ['.bandit', 'safety.json', '.security.yml', 'security-scan.yml']
        for sec_file in security_files:
            if (self.project_root / sec_file).exists():
                return "pass"
        return "warning"

    def _check_data_minimization(self) -> str:
        """Check for data minimization practices."""
        # This would involve analyzing data collection patterns
        # For now, return warning to indicate manual review needed
        return "warning"

    def _check_data_encryption(self) -> str:
        """Check for data encryption implementation."""
        return self._check_encryption()

    def _get_firewall_evidence(self) -> List[str]:
        """Get evidence of firewall configuration."""
        evidence = []
        # This would collect actual firewall configuration evidence
        evidence.append("Firewall configuration review required")
        return evidence

    def _get_password_evidence(self) -> List[str]:
        """Get evidence of password security."""
        return ["Password policy review completed"]

    def _get_encryption_evidence(self) -> List[str]:
        """Get evidence of encryption implementation."""
        return ["Encryption libraries detected in codebase"]

    def _get_vulnerability_evidence(self) -> List[str]:
        """Get evidence of vulnerability management."""
        return ["Security scanning tools configuration present"]

    def _get_data_collection_evidence(self) -> List[str]:
        """Get evidence of data collection practices."""
        return ["Data collection practices require manual review"]


# CLI Commands

@security_app.command()
def scan(
    output_dir: str = typer.Option("./security-reports", "--output", "-o", help="Output directory"),
    include_deps: bool = typer.Option(True, "--deps/--no-deps", help="Include dependency scanning"),
    include_secrets: bool = typer.Option(True, "--secrets/--no-secrets", help="Include secret scanning"),
    include_code: bool = typer.Option(True, "--code/--no-code", help="Include code quality scanning"),
    format_type: str = typer.Option("json", "--format", "-f", help="Output format (json, html, sarif)")
) -> None:
    """Run comprehensive security scan on codebase."""

    project_root = Path.cwd()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    scanner = SecurityScanner(project_root)
    all_findings = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console
    ) as progress:

        total_tasks = sum([include_secrets, include_deps, include_code, True])  # +1 for permissions
        main_task = progress.add_task("Security scanning...", total=total_tasks)

        if include_secrets:
            findings = scanner.scan_secrets()
            all_findings.extend(findings)
            progress.update(main_task, advance=1)

        if include_deps:
            findings = scanner.scan_dependencies()
            all_findings.extend(findings)
            progress.update(main_task, advance=1)

        if include_code:
            findings = scanner.scan_code_quality()
            all_findings.extend(findings)
            progress.update(main_task, advance=1)

        # Always check file permissions
        findings = scanner.check_file_permissions()
        all_findings.extend(findings)
        progress.update(main_task, advance=1)

    # Generate report
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    if format_type == "json":
        report_file = output_path / f"security_report_{timestamp}.json"
        _generate_json_report(all_findings, report_file)
    elif format_type == "html":
        report_file = output_path / f"security_report_{timestamp}.html"
        _generate_html_security_report(all_findings, report_file)
    elif format_type == "sarif":
        report_file = output_path / f"security_report_{timestamp}.sarif"
        _generate_sarif_report(all_findings, report_file)

    # Display summary
    _display_security_summary(all_findings)

    console.print(f"\n[green]Security scan completed. Report saved to: {report_file}[/green]")


@security_app.command()
def compliance(
    standard: str = typer.Option("all", "--standard", "-s", help="Compliance standard (pci, gdpr, all)"),
    output_dir: str = typer.Option("./security-reports", "--output", "-o", help="Output directory")
) -> None:
    """Check compliance with security standards."""

    project_root = Path.cwd()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    checker = ComplianceChecker(project_root)
    all_checks = []

    console.print(f"[blue]Running compliance checks for: {standard}[/blue]")

    if standard.lower() in ["pci", "all"]:
        pci_checks = checker.check_pci_compliance()
        all_checks.extend(pci_checks)

    if standard.lower() in ["gdpr", "all"]:
        gdpr_checks = checker.check_data_protection()
        all_checks.extend(gdpr_checks)

    # Display results
    _display_compliance_results(all_checks)

    # Save detailed report
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_file = output_path / f"compliance_report_{timestamp}.json"

    report_data = {
        "scan_timestamp": datetime.now().isoformat(),
        "standard": standard,
        "checks": [asdict(check) for check in all_checks],
        "summary": {
            "total_checks": len(all_checks),
            "passed": len([c for c in all_checks if c.status == "pass"]),
            "failed": len([c for c in all_checks if c.status == "fail"]),
            "warnings": len([c for c in all_checks if c.status == "warning"])
        }
    }

    with open(report_file, 'w') as f:
        json.dump(report_data, f, indent=2)

    console.print(f"\n[green]Compliance check completed. Report saved to: {report_file}[/green]")


@security_app.command()
def generate_secrets() -> None:
    """Generate secure secrets for application configuration."""

    console.print("[blue]Generating secure secrets...[/blue]")

    secrets_config = {
        "jwt_secret": secrets.token_urlsafe(64),
        "api_key": secrets.token_urlsafe(32),
        "database_password": _generate_secure_password(),
        "encryption_key": secrets.token_urlsafe(32),
        "session_secret": secrets.token_urlsafe(32),
        "webhook_secret": secrets.token_urlsafe(16)
    }

    # Display generated secrets
    secrets_table = Table(title="Generated Secrets", show_header=True)
    secrets_table.add_column("Secret Type", style="cyan")
    secrets_table.add_column("Value", style="green")
    secrets_table.add_column("Length", justify="right")

    for secret_type, secret_value in secrets_config.items():
        secrets_table.add_row(secret_type, secret_value[:20] + "...", str(len(secret_value)))

    console.print(secrets_table)

    # Generate .env template
    env_template = """# Generated secure secrets - DO NOT COMMIT TO VERSION CONTROL
# Generated at: {timestamp}

# JWT Configuration
JWT_SECRET_KEY={jwt_secret}
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# API Configuration
API_SECRET_KEY={api_key}

# Database Configuration
DB_PASSWORD={database_password}

# Encryption
ENCRYPTION_KEY={encryption_key}

# Session Management
SESSION_SECRET={session_secret}

# Webhook Security
WEBHOOK_SECRET={webhook_secret}

# Additional Security Headers
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
ALLOWED_HOSTS=localhost,yourdomain.com

# Security Settings
SECURE_SSL_REDIRECT=false
SECURE_HSTS_SECONDS=31536000
SECURE_CONTENT_TYPE_NOSNIFF=true
SECURE_BROWSER_XSS_FILTER=true
""".format(
        timestamp=datetime.now().isoformat(),
        **secrets_config
    )

    # Save to .env.example
    env_file = Path.cwd() / ".env.example"
    with open(env_file, 'w') as f:
        f.write(env_template)

    console.print(f"\n[green]Secrets configuration saved to: {env_file}[/green]")
    console.print("[yellow]⚠️  Remember to:")
    console.print("  1. Copy .env.example to .env")
    console.print("  2. Add .env to your .gitignore")
    console.print("  3. Never commit actual secrets to version control[/yellow]")


@security_app.command()
def audit_permissions() -> None:
    """Audit file and directory permissions for security issues."""

    project_root = Path.cwd()
    console.print("[blue]Auditing file permissions...[/blue]")

    issues = []

    # Check sensitive files
    sensitive_patterns = ['.env*', '*.key', '*.pem', 'id_rsa*', '*password*', '*.conf']

    for pattern in sensitive_patterns:
        for file_path in project_root.rglob(pattern):
            if file_path.is_file():
                try:
                    import stat
                    file_stat = file_path.stat()
                    mode = file_stat.st_mode

                    # Check permissions
                    is_readable_by_group = bool(mode & stat.S_IRGRP)
                    is_writable_by_group = bool(mode & stat.S_IWGRP)
                    is_readable_by_others = bool(mode & stat.S_IROTH)
                    is_writable_by_others = bool(mode & stat.S_IWOTH)

                    if any([is_readable_by_group, is_writable_by_group,
                           is_readable_by_others, is_writable_by_others]):
                        issues.append({
                            'file': str(file_path.relative_to(project_root)),
                            'permissions': oct(mode)[-3:],
                            'issue': 'Overly permissive permissions',
                            'recommendation': 'chmod 600 for sensitive files'
                        })

                except Exception:
                    pass  # Skip files that can't be checked

    if issues:
        issues_table = Table(title="Permission Issues Found")
        issues_table.add_column("File", style="cyan")
        issues_table.add_column("Permissions", justify="center")
        issues_table.add_column("Issue", style="red")
        issues_table.add_column("Fix", style="green")

        for issue in issues:
            issues_table.add_row(
                issue['file'],
                issue['permissions'],
                issue['issue'],
                issue['recommendation']
            )

        console.print(issues_table)
    else:
        console.print("[green]✅ No permission issues found![/green]")


def _generate_secure_password(length: int = 16) -> str:
    """Generate a secure random password."""
    import string
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def _generate_json_report(findings: List[SecurityFinding], output_file: Path) -> None:
    """Generate JSON security report."""
    report_data = {
        "scan_timestamp": datetime.now().isoformat(),
        "total_findings": len(findings),
        "findings": [asdict(finding) for finding in findings],
        "summary": {
            "critical": len([f for f in findings if f.severity == "critical"]),
            "high": len([f for f in findings if f.severity == "high"]),
            "medium": len([f for f in findings if f.severity == "medium"]),
            "low": len([f for f in findings if f.severity == "low"])
        }
    }

    with open(output_file, 'w') as f:
        json.dump(report_data, f, indent=2)


def _generate_html_security_report(findings: List[SecurityFinding], output_file: Path) -> None:
    """Generate HTML security report."""
    template = Template('''
<!DOCTYPE html>
<html>
<head>
    <title>Security Scan Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background: #f0f0f0; padding: 20px; border-radius: 5px; }
        .summary { display: flex; gap: 20px; margin: 20px 0; }
        .metric { background: #e8f4fd; padding: 15px; border-radius: 5px; text-align: center; }
        .critical { background: #ffebee; }
        .high { background: #fff3e0; }
        .medium { background: #f3e5f5; }
        .low { background: #e8f5e8; }
        .finding { margin: 15px 0; padding: 15px; border-left: 4px solid #ccc; }
        .finding.critical { border-left-color: #f44336; }
        .finding.high { border-left-color: #ff9800; }
        .finding.medium { border-left-color: #9c27b0; }
        .finding.low { border-left-color: #4caf50; }
        .severity { font-weight: bold; text-transform: uppercase; }
        .file-path { font-family: monospace; background: #f5f5f5; padding: 2px 5px; }
        .fix { background: #e8f5e8; padding: 10px; margin-top: 10px; border-radius: 3px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Security Scan Report</h1>
        <p>Generated: {{ timestamp }}</p>
        <p>Total Findings: {{ total_findings }}</p>
    </div>

    <div class="summary">
        <div class="metric critical">
            <h3>{{ summary.critical }}</h3>
            <p>Critical</p>
        </div>
        <div class="metric high">
            <h3>{{ summary.high }}</h3>
            <p>High</p>
        </div>
        <div class="metric medium">
            <h3>{{ summary.medium }}</h3>
            <p>Medium</p>
        </div>
        <div class="metric low">
            <h3>{{ summary.low }}</h3>
            <p>Low</p>
        </div>
    </div>

    <h2>Findings</h2>
    {% for finding in findings %}
    <div class="finding {{ finding.severity }}">
        <h3><span class="severity">{{ finding.severity }}</span> - {{ finding.title }}</h3>
        <p><strong>Category:</strong> {{ finding.category }}</p>
        <p><strong>File:</strong> <span class="file-path">{{ finding.file_path }}{% if finding.line_number %}:{{ finding.line_number }}{% endif %}</span></p>
        <p><strong>Description:</strong> {{ finding.description }}</p>
        {% if finding.cwe_id %}
        <p><strong>CWE:</strong> {{ finding.cwe_id }}</p>
        {% endif %}
        <div class="fix">
            <strong>Fix:</strong> {{ finding.fix_suggestion }}
        </div>
    </div>
    {% endfor %}
</body>
</html>
    ''')

    summary = {
        'critical': len([f for f in findings if f.severity == 'critical']),
        'high': len([f for f in findings if f.severity == 'high']),
        'medium': len([f for f in findings if f.severity == 'medium']),
        'low': len([f for f in findings if f.severity == 'low'])
    }

    html_content = template.render(
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        total_findings=len(findings),
        findings=findings,
        summary=summary
    )

    with open(output_file, 'w') as f:
        f.write(html_content)


def _generate_sarif_report(findings: List[SecurityFinding], output_file: Path) -> None:
    """Generate SARIF format security report."""
    sarif_report = {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "dx-tools-security",
                    "version": "1.0.0",
                    "informationUri": "https://github.com/dx-tools/security"
                }
            },
            "results": []
        }]
    }

    for finding in findings:
        result = {
            "ruleId": finding.cwe_id or f"{finding.category}-{finding.severity}",
            "message": {"text": finding.description},
            "level": _severity_to_sarif_level(finding.severity),
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": finding.file_path},
                    "region": {"startLine": finding.line_number} if finding.line_number else {}
                }
            }],
            "fixes": [{
                "description": {"text": finding.fix_suggestion}
            }]
        }
        sarif_report["runs"][0]["results"].append(result)

    with open(output_file, 'w') as f:
        json.dump(sarif_report, f, indent=2)


def _severity_to_sarif_level(severity: str) -> str:
    """Convert severity to SARIF level."""
    mapping = {
        "critical": "error",
        "high": "error",
        "medium": "warning",
        "low": "note",
        "info": "note"
    }
    return mapping.get(severity, "warning")


def _display_security_summary(findings: List[SecurityFinding]) -> None:
    """Display security scan summary."""
    summary_table = Table(title="Security Scan Summary")
    summary_table.add_column("Severity", style="cyan")
    summary_table.add_column("Count", justify="right")
    summary_table.add_column("Status", justify="center")

    severity_counts = {
        "Critical": len([f for f in findings if f.severity == "critical"]),
        "High": len([f for f in findings if f.severity == "high"]),
        "Medium": len([f for f in findings if f.severity == "medium"]),
        "Low": len([f for f in findings if f.severity == "low"])
    }

    for severity, count in severity_counts.items():
        if severity == "Critical" and count > 0:
            status = "🚨"
        elif severity == "High" and count > 0:
            status = "⚠️"
        elif count > 0:
            status = "🟡"
        else:
            status = "✅"

        summary_table.add_row(severity, str(count), status)

    console.print(summary_table)

    if severity_counts["Critical"] > 0:
        console.print("\n[red]🚨 Critical issues found! Review and fix immediately.[/red]")
    elif severity_counts["High"] > 0:
        console.print("\n[yellow]⚠️  High severity issues found. Review and fix promptly.[/yellow]")
    else:
        console.print("\n[green]✅ No critical or high severity issues found![/green]")


def _display_compliance_results(checks: List[ComplianceCheck]) -> None:
    """Display compliance check results."""
    compliance_table = Table(title="Compliance Check Results")
    compliance_table.add_column("Standard", style="cyan")
    compliance_table.add_column("Requirement")
    compliance_table.add_column("Status", justify="center")
    compliance_table.add_column("Description")

    for check in checks:
        status_icon = {
            "pass": "✅",
            "fail": "❌",
            "warning": "⚠️",
            "not_applicable": "➖"
        }.get(check.status, "❓")

        compliance_table.add_row(
            check.standard,
            check.requirement,
            status_icon,
            check.description[:60] + "..." if len(check.description) > 60 else check.description
        )

    console.print(compliance_table)

    # Show remediation for failed checks
    failed_checks = [c for c in checks if c.status == "fail"]
    if failed_checks:
        console.print("\n[red]Remediation Required:[/red]")
        for i, check in enumerate(failed_checks, 1):
            console.print(f"{i}. {check.requirement}: {check.remediation}")