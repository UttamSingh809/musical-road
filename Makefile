.PHONY: install test test-fast lint format format-check typecheck ci

install:
	uv sync --all-extras

test:
	uv run pytest -q

test-fast:
	uv run pytest -q -m "not slow"

lint:
	uv run ruff check .

format:
	uv run ruff format .

format-check:
	uv run ruff format --check .

typecheck:
	uv run basedpyright src

ci: lint format-check typecheck test