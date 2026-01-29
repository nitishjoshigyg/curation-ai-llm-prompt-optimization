# Quick Command Reference

## Poetry Setup & Activation

### Initial Setup
```bash
# Install Poetry (if not installed)
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install

# Activate Poetry shell
poetry shell
```

### Quick Setup Script
```bash
./setup.sh
poetry shell
```

## Running Scripts

### With Poetry Shell Activated
```bash
# Activate shell first
poetry shell

# Then run scripts normally
python test_tour_loader.py
python prompt_optimizer.py --data data.csv --prompt "Your prompt"
```

### Without Activating Shell
```bash
poetry run python test_tour_loader.py
poetry run python prompt_optimizer.py --data data.csv --prompt "Your prompt"
```

## Testing Tour Data Loader

### Setup Spark Connect
```bash
export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=<token>;x-databricks-cluster-id=<cluster-id>"
```

### Run Test
```bash
poetry shell
python test_tour_loader.py
```

## Prompt Optimizer

### Basic Usage
```bash
poetry shell
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt "Your initial prompt here" \
    --max-iterations 10
```

### With Output File
```bash
poetry shell
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt prompt.txt \
    --target-f1 0.95 \
    --output results.json
```

## Development Commands

### Run Tests
```bash
poetry run pytest
poetry run pytest --cov
```

### Format Code
```bash
poetry run black .
poetry run ruff check .
poetry run mypy .
```

### Add Dependencies
```bash
poetry add package-name
poetry add --group dev package-name
```

### Update Dependencies
```bash
poetry update
```

## Deactivate Shell

```bash
exit
# Or press Ctrl+D
```
