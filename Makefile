# Treat these names as commands, even if files with the same names exist.
.PHONY: quality lint format-check format-workflows type test fix-lint format fix clean_python clean

# Run the checks used by CI: lint, formatting, typing, and tests.
quality: lint format-check type test

# Check Python files for Ruff lint violations without changing them.
lint:
	uv run ruff check .

# Verify Python formatting without changing files.
format-check:
	uv run ruff format --check .

# Check Python types with ty.
type:
	uv run ty check .

# Run the complete test suite with verbose pytest output.
test:
	uv run pytest -v .

# Apply Ruff's automatic lint fixes to Python files.
fix-lint:
	uv run ruff check --fix .

# Format Python files in place with Ruff.
format:
	uv run ruff format .

# Apply automatic Python lint and formatting fixes.
fix: fix-lint format

# Remove Python build and distribution output directories.
clean_python:
	rm -rf ./dist ./build

# Run Python cleanup and print a completion message.
clean: clean_python
	@echo clean
