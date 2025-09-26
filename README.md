# Developer Experience Tools

A CLI toolkit to streamline development workflows and improve code quality. Built to solve real problems I've encountered working with legacy systems and team onboarding.

## Quick Start

```bash
# Install dependencies
pip install -e .

# Check your environment
python -m cli.main status

# Initialize a new project
python -m cli.main init --template fastapi-microservice my-service

# Generate API endpoints
python -m cli.main generate api --model User --crud
```

## Features

### Code Generation
Generate boilerplate code for common patterns:
- FastAPI CRUD endpoints with validation
- Database models and services
- Test suites with fixtures
- Project templates

### Legacy Migration
Tools for migrating PHP codebases to Python:
- Convert PHP classes to Pydantic models
- Generate compatibility layers
- API endpoint migration
- Automated test generation

### Performance Monitoring
Real-time system monitoring and profiling:
- CPU, memory, and disk usage tracking
- Python code profiling with reports
- Log analysis for performance issues
- Benchmark automation

### Team Tools
Automate team workflows:
- Personalized onboarding plans
- Team dashboard generation
- Knowledge base structure
- Project templates for consistency

### Security Scanning
Automated security checks:
- Secret detection in code
- Dependency vulnerability scanning
- Code security patterns
- Compliance checking (PCI-DSS, GDPR)

### Development Automation
Quality and consistency tools:
- Code formatting (black, isort, ruff)
- Type checking with mypy
- Pre-commit hook setup
- Environment configuration

## Commands

```bash
# Project initialization
dx-tools init --template fastapi-microservice my-api
dx-tools init --template legacy-migration payment-system

# Code generation
dx-tools generate api --model Payment --crud --with-auth
dx-tools generate migrate-php --class PaymentProcessor --output ./migrated

# Quality checks
dx-tools check all --fix
dx-tools security scan --output ./reports

# Performance monitoring
dx-tools monitor system --duration 300
dx-tools monitor profile script.py --format html

# Team management
dx-tools team init
dx-tools team onboard "New Developer" --role "Software Engineer"

# Environment setup
dx-tools setup-env --with-docker --with-pre-commit
```

## Architecture

The CLI is built with:
- **Typer** for command-line interface
- **Rich** for beautiful terminal output
- **Jinja2** for template generation
- **Pydantic** for data validation
- **AsyncIO** for concurrent operations

Key design principles:
- Extensible plugin architecture
- Sensible defaults with customization options
- Progress indicators for long operations
- Comprehensive error handling

## Development

```bash
# Clone and install
git clone <repo-url>
cd developer-experience-tools
pip install -e .

# Run tests
python -m pytest

# Check code quality
python -m cli.main check all --fix
```

## Use Cases

### Legacy System Migration
When migrating a PHP payment system to Python:
1. Use `migrate-php` to convert classes
2. Generate compatibility layers for gradual migration
3. Create comprehensive tests
4. Monitor performance during transition

### New Team Member Onboarding
For bringing new developers up to speed:
1. Generate personalized onboarding plan
2. Set up development environment automatically
3. Provide project templates and guidelines
4. Track progress with team dashboard

### Security Compliance
For maintaining security standards:
1. Regular security scanning
2. Dependency vulnerability checks
3. Compliance validation
4. Automated reporting

## Configuration

The tool uses sensible defaults but can be configured via:
- `.dx-tools/` directory for project settings
- Environment variables for secrets
- Command-line flags for one-off changes

## Contributing

This project follows standard Python practices:
- Type hints for all public APIs
- Comprehensive test coverage
- Documentation for user-facing features
- Security-first development approach