.PHONY: help install install-dev test test-cov lint lint-fix format type-check security-check pre-commit setup-hooks clean run dev migrate migrate-create migrate-downgrade docker-build docker-run check-all

help:
	@echo "Available commands:"
	@echo "  help           Show this help message"
	@echo "  install        Install production dependencies"
	@echo "  install-dev    Install all dependencies including dev tools"
	@echo "  test           Run tests"
	@echo "  test-cov       Run tests with coverage"
	@echo "  lint           Run linter (ruff)"
	@echo "  lint-fix       Run linter with autofix"
	@echo "  format         Format code (ruff format)"
	@echo "  type-check     Run type checker (mypy)"
	@echo "  security-check Run security scanner (bandit)"
	@echo "  pre-commit     Run all pre-commit hooks"
	@echo "  setup-hooks    Install the pre-commit git hook"
	@echo "  clean          Clean cache files"
	@echo "  run            Run the application (uvicorn)"
	@echo "  dev            Run the application in development mode (fastapi dev, autoreload)"
	@echo "  migrate        Apply alembic migrations"
	@echo "  migrate-create Create a new alembic revision (name=...)"
	@echo "  migrate-downgrade Downgrade one alembic revision"
	@echo "  check-all      Run lint, type-check, security-check, test"

# Installation
install:
	uv sync

install-dev:
	uv sync --group dev

# Testing
test:
	uv run pytest -v

test-cov:
	uv run pytest --cov=app --cov-report=html --cov-report=term

# Code quality
lint:
	uv run ruff check .

lint-fix:
	uv run ruff check --fix .

format:
	uv run ruff format .

type-check:
	uv run mypy app

security-check:
	uv run bandit -r app -c bandit.yaml

# Pre-commit
pre-commit:
	uv run pre-commit run --all-files

setup-hooks:
	uv run pre-commit install

# Cleanup
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +

# Development
run:
	uv run uvicorn main:app --host 0.0.0.0 --port 8000

dev:
	uv run fastapi dev

# Database
migrate:
	uv run alembic upgrade head

migrate-create:
	uv run alembic revision --autogenerate -m "$(name)"

migrate-downgrade:
	uv run alembic downgrade -1

# Docker
docker-build:
	docker build -t agentic-fastapi .

docker-run:
	docker run -p 8000:8000 agentic-fastapi

# All quality checks
check-all: lint type-check security-check test
	@echo "All checks passed!"
