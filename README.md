# Agentic Prompt Optimizer for Binary Classification

An intelligent system that iteratively improves prompts for binary classification tasks using LangChain and OpenAI. The system tests prompts against labeled data, calculates precision and recall, analyzes errors, and uses LLMs to automatically refine the prompt.

## Features

- **Automated Testing**: Tests prompts against labeled CSV data
- **Metric Calculation**: Calculates precision, recall, and F1 score
- **Error Analysis**: Identifies false positives and false negatives
- **Iterative Improvement**: Uses LLMs to analyze errors and improve prompts
- **Convergence Detection**: Stops when improvement plateaus or target metrics are reached

## Installation

### Using Poetry (Recommended)

1. **Install Poetry** (if not already installed):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   # Or: pip install poetry
   # Or: brew install poetry  # macOS
   ```

2. **Install dependencies and activate shell**:
   ```bash
   poetry install
   poetry shell
   ```

   Or use the setup script:
   ```bash
   ./setup.sh
   poetry shell
   ```

3. **Set your OpenAI API key**:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

   Or create a `.env` file:
   ```
   OPENAI_API_KEY=your-api-key-here
   ```

### Using pip (Alternative)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set your OpenAI API key:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

See `POETRY_SETUP.md` for detailed Poetry setup instructions.

## Usage

### Basic Usage

```bash
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt "Your initial prompt here" \
    --max-iterations 10
```

### Using a Prompt File

```bash
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt prompt.txt \
    --max-iterations 10 \
    --target-f1 0.95
```

### Advanced Options

```bash
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt prompt.txt \
    --max-iterations 15 \
    --target-f1 0.95 \
    --min-improvement 0.02 \
    --test-model gpt-4o-mini \
    --improve-model gpt-4o \
    --output results.json
```

## CSV Data Format

Your labeled data CSV file must have two columns:
- `input`: The text input to classify
- `label`: The true label (`yes` or `no`)

Example `labeled_data.csv`:
```csv
input,label
"This text follows the guidelines perfectly",yes
"This text violates the rules",no
"Another compliant example",yes
```

## Programmatic Usage

```python
from optimizer import PromptOptimizer

# Initialize optimizer
optimizer = PromptOptimizer(
    test_model="gpt-4o-mini",
    improve_model="gpt-4o"
)

# Run optimization
results = optimizer.optimize(
    initial_prompt="Your prompt here...",
    labeled_data_path="labeled_data.csv",
    max_iterations=10,
    target_f1=0.95
)

# Access results
print(f"Best F1 Score: {results['best_metrics'].f1_score}")
print(f"Best Prompt: {results['best_prompt']}")
```

### Module Structure

The codebase is organized into logical modules:

- **`models.py`**: Data classes (`EvaluationMetrics`, `PredictionResult`)
- **`tester.py`**: `PromptTester` class for testing prompts and calculating metrics
- **`improver.py`**: `PromptImprover` class for analyzing errors and improving prompts
- **`data_loader.py`**: Utilities for loading labeled CSV data
- **`optimizer.py`**: `PromptOptimizer` class that orchestrates the optimization loop
- **`prompt_optimizer.py`**: CLI entry point

## How It Works

1. **Testing Phase**: The system tests the current prompt against all labeled examples
2. **Metric Calculation**: Calculates precision, recall, F1 score, and confusion matrix
3. **Error Analysis**: Identifies false positives and false negatives
4. **Prompt Improvement**: Uses an LLM to analyze errors and generate an improved prompt
5. **Iteration**: Repeats until convergence, target metrics, or max iterations

## Output

The system prints:
- Metrics for each iteration (precision, recall, F1)
- Confusion matrix counts (TP, TN, FP, FN)
- Best prompt and metrics at the end

If `--output` is specified, results are saved as JSON with:
- Best prompt
- Best metrics
- Full iteration history

## Parameters

- `--data`: Path to CSV file with labeled data (required)
- `--prompt`: Initial prompt as string or path to file (required)
- `--max-iterations`: Maximum number of optimization iterations (default: 10)
- `--target-f1`: Target F1 score - stops if reached (optional)
- `--min-improvement`: Minimum F1 improvement to continue (default: 0.01)
- `--test-model`: Model for testing prompts (default: gpt-4o-mini)
- `--improve-model`: Model for improving prompts (default: gpt-4o)
- `--output`: Output file path for results JSON (optional)

## Example Workflow

1. Prepare your labeled CSV data
2. Write an initial prompt
3. Run the optimizer:
   ```bash
   python prompt_optimizer.py --data data.csv --prompt initial_prompt.txt
   ```
4. Review the best prompt and metrics
5. Use the optimized prompt in your application

## Notes

- The system expects binary labels: `yes`/`no` (case-insensitive)
- Uses GPT-4o-mini for testing (faster, cheaper) and GPT-4o for improvement (better reasoning)
- Automatically extracts labels from LLM responses
- Handles various response formats (yes/no, true/false, etc.)
