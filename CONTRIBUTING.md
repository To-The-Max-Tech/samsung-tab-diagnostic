# Contributing to Samsung Galaxy Tab Diagnostic Assistant

Thank you for your interest in contributing! This document explains how to contribute to the project.

## Code of Conduct

This project follows open source community principles. Be respectful, constructive, and professional in all interactions.

## How to Contribute

### Reporting Issues

Use the GitHub issue tracker to report bugs or suggest features:

1. Check existing issues to avoid duplicates
2. Use clear, descriptive titles
3. Include relevant details (device model, Ubuntu version, error messages)
4. Tag issues with appropriate labels

### Pull Requests

1. Fork the repository
2. Create a feature branch from `main`
3. Make your changes
4. Write tests for new functionality
5. Ensure all tests pass
6. Submit a pull request with a clear description

## Development Setup

### Prerequisites

- Ubuntu 22.04 LTS or 24.04 LTS
- Python 3.10+
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR-USERNAME/samsung-galaxy-tab-diagnostic-assistant.git
cd samsung-galaxy-tab-diagnostic-assistant

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install development dependencies
python3 -m pip install --upgrade pip
pip install pytest pytest-cov
```

## Development Workflow

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_usb.py -v
```

### Code Style

This project follows PEP 8 Python style guidelines. Use a linter like `ruff` or `flake8`:

```bash
# Install linter
pip install ruff

# Check code
ruff check src/
```

### Commit Messages

Use conventional commit format:
- `feat: add USB device enumeration`
- `fix: handle ADB connection timeout`
- `docs: update troubleshooting guide`
- `test: add USB parsing unit tests`

## Project Structure

```
samsung-galaxy-tab-diagnostic-assistant/
├── src/samdiagnostics/           # Main package
│   ├── __init__.py
│   ├── main.py                   # CLI entry point
│   ├── diagnostics/              # Diagnostic modules
│   │   ├── usb.py               # USB diagnostics
│   │   ├── adb.py               # ADB diagnostics
│   │   └── network.py           # Network diagnostics
│   ├── reporting/                # Report generation
│   │   ├── json_report.py
│   │   └── markdown_report.py
│   └── ai/                       # AI integration (optional)
│       ├── ollama.py
│       └── openrouter.py
├── tests/                        # Unit tests
│   ├── test_usb.py
│   ├── test_adb.py
│   └── test_network.py
├── docs/                         # Documentation
├── scripts/                      # Utility scripts
└── requirements.txt              # Dependencies
```

## Security Considerations

⚠️ **Important**: This tool is designed for read-only diagnostics only.

- Never modify device partitions
- Never attempt to bypass security mechanisms
- Always obtain user authorization before connecting to devices
- Review reports for sensitive data before sharing

If you discover a security vulnerability, please report it privately. See SECURITY.md for details.

## Areas for Contribution

Potential areas include:

- Python diagnostic modules
- USB hardware identification
- Android connectivity diagnostics
- Automated testing
- Documentation
- AI integration
- Report generation
- User interface development

## Getting Help

- Open a GitHub discussion for broader questions
- Check existing issues before creating new ones
- Be patient with maintainers who are volunteers

## License

By contributing, you agree that your contributions will be licensed under the project's license (MIT pending).

---

Thank you for helping make this project better!