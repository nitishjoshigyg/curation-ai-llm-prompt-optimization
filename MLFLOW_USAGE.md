# MLflow Integration

The prompt optimizer now logs all important data to MLflow for tracking and analysis.

## What Gets Logged

### Metrics (per iteration)
- `precision` - Precision score
- `recall` - Recall score  
- `f1_score` - F1 score
- `iteration_{N}_precision`, `iteration_{N}_recall`, `iteration_{N}_f1_score` - Per-iteration metrics
- `iteration_{N}_true_positives`, `iteration_{N}_true_negatives`, etc. - Confusion matrix counts

### Best Metrics
- `best_precision` - Best precision achieved
- `best_recall` - Best recall achieved
- `best_f1_score` - Best F1 score achieved

### Parameters
- `max_iterations` - Maximum iterations configured
- `min_improvement_threshold` - Minimum improvement threshold
- `target_f1` - Target F1 score (if set)
- `use_tour_format` - Whether using tour format
- `test_model` - Model used for testing
- `improve_model` - Model used for improvement
- `data_path` - Path to data file
- `num_samples` - Number of samples

### Artifacts

**Per Iteration:**
- `predictions/predictions_iteration_{N}.json` - Predictions for iteration N
- `prompts/prompt_iteration_{N}.txt` - Prompt used in iteration N

**Final:**
- `predictions.json` - All predictions from all iterations
- `best_prompt.txt` - Best prompt found

## Usage

### Basic Usage

```bash
poetry shell
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --max-iterations 10 \
    --run-name my-experiment-run-1 \
    --limit 5
```

**Note:** 
- By default, results are logged to Databricks MLflow (`/Shared/sdp/prompt-agent/experiments`)
- Use `--limit 5` to test with only 5 tours for quick testing
- To use local MLflow instead, add `--mlflow-tracking-uri ./mlruns`

### With Custom MLflow Tracking URI

**Local MLflow Server:**
```bash
python prompt_optimizer.py \
    --data data.json \
    --prompt prompt.txt \
    --mlflow-tracking-uri "http://localhost:5000" \
    --mlflow-experiment "my-experiments" \
    --run-name "test-run-1"
```

**Databricks MLflow:**
```bash
python prompt_optimizer.py \
    --data data.json \
    --prompt prompt.txt \
    --mlflow-tracking-uri "databricks" \
    --mlflow-experiment "/Shared/sdp/prompt-agent/experiments" \
    --run-name "test-run-1"
```

See [DATABRICKS_MLFLOW_SETUP.md](DATABRICKS_MLFLOW_SETUP.md) for detailed Databricks setup instructions.

### Command Line Options

- `--mlflow-tracking-uri` - MLflow tracking URI (default: local `./mlruns`). Use `"databricks"` to log to Databricks MLflow
- `--mlflow-experiment` - Experiment name (default: "prompt agent")
- `--run-name` - Run name (required)
- `--limit` - Limit number of tours/samples to use (optional, for testing)

## Viewing Results

### Using MLflow UI

Start MLflow UI:
```bash
mlflow ui
```

Then open http://localhost:5000 in your browser.

### Programmatically

```python
import mlflow

# List experiments
experiments = mlflow.search_experiments()
for exp in experiments:
    print(f"Experiment: {exp.name}")

# Get run
run = mlflow.get_run("run-id-here")
print(f"Metrics: {run.data.metrics}")
print(f"Params: {run.data.params}")

# Download artifacts
mlflow.artifacts.download_artifacts(run_id="run-id-here", dst_path="./artifacts")
```

## Predictions.json Structure

The `predictions.json` file contains all predictions from all iterations:

```json
[
  {
    "iteration": 1,
    "tour_id": 12345,
    "true_label": "yes",
    "predicted_label": "yes",
    "is_correct": true,
    "prediction_type": "tp"
  },
  {
    "iteration": 1,
    "tour_id": 67890,
    "true_label": "no",
    "predicted_label": "yes",
    "is_correct": false,
    "prediction_type": "fp"
  }
]
```

## Example Workflow

1. **Run optimization:**
   ```bash
   python prompt_optimizer.py \
       --data /tmp/tour_data_curation_6.json \
       --prompt my_prompt.txt \
       --use-tour-format \
       --max-iterations 5 \
       --run-name curation-6-experiment-1 \
       --limit 5
   ```

2. **View results:**
   ```bash
   mlflow ui
   # Open http://localhost:5000
   ```

4. **Download artifacts:**
   ```python
   import mlflow
   mlflow.artifacts.download_artifacts(
       run_id="your-run-id",
       artifact_path="predictions.json",
       dst_path="./"
   )
   ```

## Files Created

During execution, temporary files are created and then cleaned up:
- `predictions_iteration_{N}.json` - Per-iteration predictions (cleaned up)
- `prompt_iteration_{N}.txt` - Per-iteration prompts (cleaned up)
- `predictions.json` - Final predictions (saved to MLflow)
- `best_prompt.txt` - Best prompt (saved to MLflow)

All artifacts are saved to MLflow and can be retrieved later.
