.PHONY: check lint format-check types test

# CI order; stops at the first failure.
check: lint format-check types test

lint:
	uv run ruff check
format-check:
	uv run ruff format --check
types:
	uv run pyright
test:
	uv run pytest
