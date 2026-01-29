# Databricks MLflow Setup

This guide explains how to configure the prompt optimizer to log results to Databricks MLflow.

## How It Works

When you set `--mlflow-tracking-uri` to `"databricks"`, MLflow automatically connects to your Databricks workspace. This works similarly to how the `curation-ai` repository handles MLflow tracking.

## Prerequisites

1. **Databricks CLI Authentication**: You need to be authenticated with Databricks CLI
2. **Databricks Workspace Access**: You need access to the Databricks workspace where you want to log experiments

## Setup

### Option 1: Using Databricks CLI (Recommended)

1. **Install Databricks CLI** (if not already installed):
   ```bash
   pip install databricks-cli
   ```

2. **Authenticate with Databricks**:
   ```bash
   databricks configure --token
   ```
   
   You'll be prompted for:
   - Databricks Host: `https://dbc-d10db17d-b6c4.cloud.databricks.com/` (or your workspace URL)
   - Token: Your Databricks personal access token

### Option 2: Using Environment Variables (Simplest)

If you already have `DATABRICKS_HOST` set, you just need to add `DATABRICKS_TOKEN`:

```bash
export DATABRICKS_HOST="https://dbc-d10db17d-b6c4.cloud.databricks.com"
export DATABRICKS_TOKEN="your-databricks-token"
```

**To get your Databricks token:**
1. Go to your Databricks workspace: https://dbc-d10db17d-b6c4.cloud.databricks.com
2. Click on your user icon (top right) → **User Settings**
3. Go to **Access Tokens** tab
4. Click **Generate New Token**
5. Give it a name (e.g., "MLflow local") and set expiration (or leave blank for no expiration)
6. Copy the token (you'll only see it once!)
7. Set it as environment variable: `export DATABRICKS_TOKEN="dapi..."`

**Quick Setup Script:**
```bash
# Set both variables
export DATABRICKS_HOST="https://dbc-d10db17d-b6c4.cloud.databricks.com"
export DATABRICKS_TOKEN="your-token-here"

# Verify they're set
echo $DATABRICKS_HOST
echo $DATABRICKS_TOKEN  # Should show your token
```

## Usage

### Basic Usage with Databricks

```bash
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --max-iterations 5 \
    --run-name test-run-1
```

**Note:** By default, results are automatically uploaded to Databricks MLflow at `/Shared/sdp/prompt-agent/experiments`. No need to specify `--mlflow-tracking-uri` or `--mlflow-experiment` unless you want to override the defaults!

**Important Notes:**
- Use `--mlflow-tracking-uri databricks` (the literal string "databricks")
- The experiment path should be a Databricks workspace path (e.g., `/Shared/sdp/prompt-agent/experiments`)
- The experiment will be created automatically if it doesn't exist

### Example Experiment Paths

- `/Shared/sdp/prompt-agent/experiments` - Shared workspace location
- `/Users/your.email@example.com/prompt-agent/experiments` - User-specific location
- `prompt-agent-experiments` - Simple name (will be created in root)

## Viewing Results in Databricks

1. **Open Databricks Workspace**
2. **Navigate to Experiments**: Click on "Experiments" in the left sidebar
3. **Find your experiment**: Search for the experiment name you specified
4. **View runs**: Click on the experiment to see all runs

## Comparison with Local MLflow

| Feature | Local (`./mlruns`) | Databricks (`databricks`) |
|---------|-------------------|--------------------------|
| Tracking URI | `./mlruns` or custom path | `databricks` |
| Experiment Path | Simple name | Workspace path (e.g., `/Shared/...`) |
| View Results | `mlflow ui` | Databricks UI |
| Authentication | None required | Databricks CLI/token required |

## Troubleshooting

### Error: "Unable to infer Databricks workspace"

**Solution**: Make sure you're authenticated:
```bash
databricks configure --token
```

### Error: "Experiment does not exist"

**Solution**: The experiment will be created automatically. Make sure:
- You have write permissions to the workspace path
- The path format is correct (starts with `/`)

### Error: "Permission denied"

**Solution**: Check that you have:
- Write access to the experiment path
- Valid Databricks token with appropriate permissions

## Example: Complete Workflow

```bash
# 1. Authenticate (if not already done)
databricks configure --token

# 2. Run optimization with Databricks tracking
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --max-iterations 10 \
    --run-name curation-6-experiment-1 \
    --mlflow-tracking-uri databricks \
    --mlflow-experiment "/Shared/sdp/prompt-agent/experiments" \
    --limit 5

# 3. View results in Databricks UI
# Navigate to: Databricks Workspace > Experiments > /Shared/sdp/prompt-agent/experiments
```

## Environment Variable Alternative

You can also set the tracking URI via environment variable:

```bash
export MLFLOW_TRACKING_URI="databricks"
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --run-name test-run-1 \
    --mlflow-experiment "/Shared/sdp/prompt-agent/experiments"
```

The `--mlflow-tracking-uri` argument will override the environment variable if both are set.
