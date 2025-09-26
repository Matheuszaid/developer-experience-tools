# Installation Guide

## Quick Install

```bash
# Clone the repository
git clone <your-repo-url>
cd developer-experience-tools

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install the package
pip install -e .

# Test installation
python -m cli.main --help
```

## Manual Testing (without full install)

If you want to test the code without installing dependencies:

```bash
# Test basic functionality
python3 test_basic.py

# Check project structure
python3 -c "from cli import main; print('CLI module loads successfully')"
```

## System Requirements

- Python 3.9 or higher
- Virtual environment (recommended)

## Core Dependencies

The project only requires these essential packages:
- `typer` - CLI framework
- `rich` - Terminal formatting
- `jinja2` - Template generation
- `pyyaml` - Configuration files
- `psutil` - System monitoring

## Development Setup

For development work:

```bash
# Install with development dependencies
pip install -e ".[dev]"

# Run code quality checks
python -m ruff check .
python -m black --check .
```

## Troubleshooting

### ImportError: No module named 'typer'
Make sure you've activated your virtual environment and installed dependencies:
```bash
source venv/bin/activate
pip install -e .
```

### Permission Errors
On some systems you might need to use `python3` instead of `python`:
```bash
python3 -m cli.main --help
```

### External Dependencies
Some features require additional system tools:
- Security scanning: Install `bandit` and `safety` separately
- Performance monitoring: Install `htop` for system monitoring
- Git operations: Requires `git` to be installed

## Usage Examples

After installation:

```bash
# Check system status
python -m cli.main status

# Generate API code
python -m cli.main generate api --model User --crud

# Monitor system performance
python -m cli.main monitor system --duration 60

# Security scan
python -m cli.main security scan

# Team onboarding
python -m cli.main team init
```