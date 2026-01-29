# Poetry Setup Guide

This project uses Poetry for dependency management. Follow these steps to set up your environment.

## Prerequisites

Install Poetry if you haven't already:

```bash
# macOS/Linux
curl -sSL https://install.python-poetry.org | python3 -

# Or using pip
pip install poetry

# Or using homebrew (macOS)
brew install poetry
```

Verify installation:
```bash
poetry --version
```

## Setup Steps

### 1. Install Dependencies

From the project root directory:

```bash
cd "/Users/nitish.joshi/Desktop/Prompt Agent"
poetry install
```

This will:
- Create a virtual environment (if it doesn't exist)
- Install all dependencies from `pyproject.toml`
- Install dev dependencies (pytest, black, ruff, mypy)

### 2. Activate Poetry Shell

To activate the Poetry shell (which activates the virtual environment):

```bash
poetry shell
```

This will:
- Activate the virtual environment
- Add Poetry's bin directory to your PATH
- Allow you to run commands directly without `poetry run`

**Alternative:** If you don't want to activate the shell, you can run commands with:
```bash
poetry run python test_tour_loader.py
poetry run pytest
```

### 3. Verify Installation

Check that dependencies are installed:

```bash
poetry run python -c "import pyspark; import langchain; print('All dependencies installed!')"
```

## Common Commands

### Running Scripts

```bash
# Activate shell first
poetry shell

# Then run scripts normally
python test_tour_loader.py
python prompt_optimizer.py --data data.csv --prompt "Your prompt"
```

Or without activating shell:

```bash
poetry run python test_tour_loader.py
poetry run python prompt_optimizer.py --data data.csv --prompt "Your prompt"
```

### Adding Dependencies

```bash
# Add a production dependency
poetry add package-name

# Add a dev dependency
poetry add --group dev package-name

# Add with version constraint
poetry add "package-name>=1.0.0"
```

### Updating Dependencies

```bash
# Update all dependencies
poetry update

# Update specific package
poetry update package-name
```

### Running Tests

```bash
poetry run pytest

# With coverage
poetry run pytest --cov

# Specific test file
poetry run pytest test_tour_loader.py
```

### Code Formatting

```bash
# Format code with black
poetry run black .

# Check formatting
poetry run black --check .

# Lint with ruff
poetry run ruff check .

# Type check with mypy
poetry run mypy .
```

## Deactivating Shell

To exit the Poetry shell:

```bash
exit
```

Or press `Ctrl+D`

## Troubleshooting

### Poetry not found

Make sure Poetry is installed and in your PATH:
```bash
export PATH="$HOME/.local/bin:$PATH"  # Add to ~/.zshrc or ~/.bashrc
```

### Virtual environment issues

If you have issues with the virtual environment:

```bash
# Remove existing virtual environment
poetry env remove python

# Recreate it
poetry install
```

### Lock file issues

If `poetry.lock` is out of sync:

```bash
# Update lock file
poetry lock --no-update

# Or update and lock
poetry update
```

## Project Structure

After setup, your project structure should look like:

```
Prompt Agent/
├── pyproject.toml          # Poetry configuration
├── poetry.lock             # Locked dependencies (generated)
├── .venv/                  # Virtual environment (created by Poetry)
├── test_tour_loader.py
├── tour_data_loader.py
├── prompt_optimizer.py
└── ...
```

## Next Steps

After setting up Poetry:

1. **Set up Spark Connect** (see `LOCAL_SETUP.md`):
   ```bash
   export SPARK_REMOTE="sc://..."
   ```

2. **Run the test**:
   ```bash
   poetry shell
   python test_tour_loader.py
   ```
