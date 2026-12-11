.PHONY: install test test-fast check-reference lint format format-check typecheck ci reproduce docker-build docker-test clean

# Install all dependencies including dev
install:
	uv sync --all-extras

# Run fast tests (exclude slow)
test-fast:
	uv run pytest -q -m "not slow"

# Verify frozen reference fixtures
check-reference:
	uv run pytest -m reference -q

# Run all tests
test:
	uv run pytest -q

# Run linting
lint:
	uv run ruff check .

# Format code
format:
	uv run ruff format .

# Check formatting without changes
format-check:
	uv run ruff format --check .

# Type checking
typecheck:
	uv run basedpyright src

# Reproduce reference project
reproduce:
	uv run road reproduce examples/reference_project.json

# Run all CI checks locally
ci: lint format-check typecheck test

# Docker targets
docker-build:
	docker build -t audio-musical-road .

docker-test: docker-build
	docker run --rm audio-musical-road --help

# Security audit
security:
	uv run pip-audit --desc

# Clean build artifacts
clean:
	rm -rf .venv __pycache__ .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true

# Full validation including slow tests
validate: ci test reproduce security

# Help
help:
	@echo "Available targets:"
	@echo "  install       - Install all dependencies"
	@echo "  test          - Run all tests"
	@echo "  test-fast     - Run tests excluding slow ones"
	@echo "  check-reference - Verify frozen reference fixtures"
	@echo "  lint          - Run ruff linter"
	@echo "  format        - Format code with ruff"
	@echo "  format-check  - Check formatting without changes"
	@echo "  typecheck     - Run basedpyright type checker"
	@echo "  reproduce     - Reproduce reference project"
	@echo "  ci            - Run all CI checks (lint, format-check, typecheck, test)"
	@echo "  validate      - Full validation including slow tests and security"
	@echo "  docker-build  - Build Docker image"
	@echo "  docker-test   - Test Docker image"
	@echo "  security      - Run pip-audit security audit"
	@echo "  clean         - Clean build artifacts"
	@echo "  help          - Show this help"