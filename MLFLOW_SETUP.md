# MLflow Setup Summary

## What Was Added

1. **MLflow Integration in `optimizer.py`**:
   - Logs precision, recall, F1 score for each iteration
   - Saves predictions.json with tour_id, true_label, predicted_label
   - Saves prompts from each iteration as artifacts
   - Logs best metrics at the end
   - Creates experiment "prompt agent" (configurable)

2. **CLI Updates in `prompt_optimizer.py`**:
   - Added `--mlflow-tracking-uri` option
   - Added `--mlflow-experiment` option (default: "prompt agent")
   - Added `--run-name` option
   - Prompts for run_name if not provided

3. **Dependencies**:
   - Added `mlflow>=2.0.0` to `pyproject.toml`

## Installation

After updating dependencies:
```bash
poetry install
```

Or manually:
```bash
pip install mlflow
```

## Usage Example

```bash
poetry shell
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --max-iterations 1 \
    --run-name test-run-1
```

## What Gets Saved

### Metrics (logged per iteration):
- `precision`, `recall`, `f1_score` (with step=iteration)
- `iteration_{N}_precision`, `iteration_{N}_recall`, etc.
- `best_precision`, `best_recall`, `best_f1_score` (final)

### Artifacts:
- `predictions/predictions_iteration_{N}.json` - Per-iteration predictions
- `prompts/prompt_iteration_{N}.txt` - Per-iteration prompts
- `predictions.json` - All predictions from all iterations
- `best_prompt.txt` - Best prompt found

### Parameters:
- All optimization settings (max_iterations, models, etc.)

## Viewing Results

```bash
# Start MLflow UI
mlflow ui

# Open http://localhost:5000
```
