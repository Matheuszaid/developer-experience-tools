#!/usr/bin/env python3
"""
Basic functionality test without external dependencies.
"""
import sys
from pathlib import Path

def test_imports():
    """Test if basic modules can be imported."""
    try:
        import cli
        print("✅ CLI module imports successfully")
        return True
    except ImportError as e:
        print(f"❌ Failed to import CLI module: {e}")
        return False

def test_project_structure():
    """Test if project structure is correct."""
    project_root = Path(__file__).parent
    expected_files = [
        'cli/main.py',
        'cli/commands/generate.py',
        'cli/commands/security.py',
        'cli/commands/monitor.py',
        'cli/commands/team.py',
        'generators/api_generator.py',
        'generators/legacy_migration.py',
        'pyproject.toml',
        'README.md'
    ]

    missing_files = []
    for file_path in expected_files:
        if not (project_root / file_path).exists():
            missing_files.append(file_path)

    if missing_files:
        print(f"❌ Missing files: {missing_files}")
        return False
    else:
        print("✅ All expected files present")
        return True

def test_syntax():
    """Test if Python files have valid syntax."""
    project_root = Path(__file__).parent
    python_files = [
        'cli/main.py',
        'cli/commands/generate.py',
        'cli/commands/security.py',
        'cli/commands/monitor.py',
        'cli/commands/team.py',
        'generators/api_generator.py',
        'generators/legacy_migration.py'
    ]

    for file_path in python_files:
        try:
            with open(project_root / file_path, 'r') as f:
                compile(f.read(), file_path, 'exec')
        except SyntaxError as e:
            print(f"❌ Syntax error in {file_path}: {e}")
            return False

    print("✅ All Python files have valid syntax")
    return True

def main():
    """Run all tests."""
    print("🧪 Testing DX Tools project...")

    tests = [
        test_project_structure,
        test_syntax,
    ]

    results = []
    for test in tests:
        results.append(test())

    if all(results):
        print("\n🎉 All tests passed! Project is ready.")
        return 0
    else:
        print("\n❌ Some tests failed. Check output above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())