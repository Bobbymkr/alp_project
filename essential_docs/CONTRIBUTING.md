# ALP Contributing Guide

## Development Setup

### Prerequisites

- Python 3.10+
- Node.js 18+ (for frontend development)
- Git

### Initial Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/your-org/alp.git
   cd alp
   ```

2. Create virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   .venv\Scripts\activate     # Windows
   ```

3. Install dependencies:
   ```bash
   pip install -e .[dev]
   ```

4. Install pre-commit hooks:
   ```bash
   pip install pre-commit
   pre-commit install
   ```

5. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env and set ALP_API_KEY
   ```

## Code Standards

### Python Style

We follow PEP 8 with the following tools:

- **Black**: Code formatting (line length: 88)
- **Ruff**: Linting
- **MyPy**: Type checking

Run all checks:
```bash
pre-commit run --all-files
```

### File Size Limits

- Maximum 300 lines per module
- Maximum 50 lines per function
- Maximum 5 arguments per function

### Security Rules

1. **Never commit secrets** - Use environment variables
2. **Validate all inputs** - Sanitize user data
3. **Use constant-time comparison** - For password/key validation
4. **Fail securely** - Default to deny access

### Code Organization

```
src/
├── __init__.py
├── core/           # Core utilities and configuration
├── security.py     # Security and authentication
├── chat.py         # Chat engine
├── ingest.py       # Document ingestion
├── analytics.py    # Analytics and metrics
└── utils/          # Helper functions

api/
├── __init__.py
├── app.py          # FastAPI application
├── routers/        # API endpoint routers
├── middleware/     # Request/response middleware
├── core/           # API core utilities
└── services/       # Business logic services
```

## Commit Guidelines

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Formatting
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance

### Examples

```
feat(security): add API key rotation support

- Add SecureKeyManager.rotate_key() method
- Add key expiration tracking
- Add rotation API endpoint

Closes #123
```

## Testing

### Run Tests

```bash
# All tests
python tests/run_full_suite.py

# Specific test file
pytest tests/test_security.py -v

# With coverage
pytest tests/ --cov=src --cov=api --cov-report=html
```

### Test Requirements

- Minimum 85% code coverage
- All tests must pass
- No security warnings from Bandit

## Pull Request Process

1. Create feature branch from `develop`
2. Make changes following code standards
3. Run pre-commit hooks locally
4. Ensure all tests pass
5. Submit PR with description
6. Wait for CI/CD approval
7. Squash and merge

## Security Reporting

Report security vulnerabilities to security@example.com

Do NOT open public issues for security problems.

## License

MIT License - see LICENSE file
