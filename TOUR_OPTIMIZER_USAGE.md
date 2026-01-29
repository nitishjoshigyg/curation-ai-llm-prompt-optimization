# Using Prompt Optimizer with Tour Data

This guide shows how to use the prompt optimizer with Tour objects from Spark, following the same pattern as curation-ai.

## Overview

The prompt optimizer now supports Tour objects using `ChatPromptTemplate` with f-string formatting, just like in the curation-ai repository.

## Step 1: Fetch Tour Data

First, fetch tour data using `tour_data_loader.py`:

```python
from tour_data_loader import load_data
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
tour_data = load_data(
    spark=spark,
    curation_id=6,
    cache_path="/tmp/tour_data_curation_6.json"
)
```

## Step 2: Prepare Labels

You need labels for each tour. Create a CSV or JSON file with tour_id and label:

**Option A: CSV file**
```csv
tour_id,label
12345,yes
67890,no
```

**Option B: JSON file**
```json
[
  {"tour_id": 12345, "label": "yes"},
  {"tour_id": 67890, "label": "no"}
]
```

**Option C: Add labels to tour data**
If your tour data JSON already has a `label` field, you can use it directly.

## Step 3: Create Prompt Template

Create a prompt file (e.g., `my_prompt.txt`) with your prompt. The prompt should be a system message that will be combined with tour content.

Example (`prompt_template_tour.txt`):
```
As a content moderation expert, your role is to evaluate activity texts...

[Your guidelines and instructions]
```

## Step 4: Run Optimization

### Using Tour Data from JSON

```bash
poetry shell
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt prompt_template_tour.txt \
    --use-tour-format \
    --max-iterations 10 \
    --output results.json
```

### Using Separate Labels File

If labels are in a separate file:

```bash
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --labels labels.csv \
    --prompt prompt_template_tour.txt \
    --use-tour-format \
    --max-iterations 10
```

## How It Works

1. **Data Loading**: 
   - Loads tour data from JSON (created by `tour_data_loader.py`)
   - Combines with labels from CSV/JSON or uses labels in tour data

2. **Tour Formatting**:
   - Extracts English text (language_id == 29) from each tour
   - Formats tour content using the content template (similar to curation-ai's `_CONTENT_TEMPLATE`)

3. **Prompt Construction**:
   - Uses `ChatPromptTemplate` with system and human messages
   - System message: Your prompt template
   - Human message: Formatted tour content with placeholders like `{title}`, `{description}`, etc.

4. **LLM Invocation**:
   - Each tour is processed one by one
   - LLM receives formatted prompt with tour data
   - Response is extracted and compared to label

## Content Template

The default content template formats tour data like this:

```
<activity>
    <title>{title}</title>
    <short_description>{short_description}</short_description>
    <full_description>{description}</full_description>
    <highlights>{highlights}</highlights>
    <inclusions>{inclusions}</inclusions>
    <exclusions>{exclusions}</exclusions>
    <know_before_you_go>{additional_information}</know_before_you_go>
    <voucher_information>{voucher_information}</voucher_information>
</activity>
```

You can customize this with `--content-template`:

```bash
python prompt_optimizer.py \
    --data tour_data.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --content-template "Title: {title}\nDescription: {description}"
```

## Example Workflow

1. **Fetch tour data**:
   ```bash
   python test_tour_loader.py  # Creates /tmp/tour_data_curation_6.json
   ```

2. **Create labels file** (if not in tour data):
   ```bash
   # Create labels.csv with tour_id and label columns
   ```

3. **Create prompt file**:
   ```bash
   # Edit my_prompt.txt with your prompt
   ```

4. **Run optimization**:
   ```bash
   python prompt_optimizer.py \
       --data /tmp/tour_data_curation_6.json \
       --prompt my_prompt.txt \
       --use-tour-format \
       --max-iterations 10 \
       --output optimized_results.json
   ```

## Data Format

The tour data JSON should have this structure (from `tour_data_loader.py`):

```json
[
  {
    "tour_id": 12345,
    "master_language_id": 29,
    "category": "tour",
    "texts": [
      {
        "language_id": 29,
        "title": "Tour Title",
        "description": "Full description...",
        "short_description": "Short desc...",
        "highlights": ["Highlight 1", "Highlight 2"],
        "inclusions": "What's included",
        "exclusions": "What's excluded",
        "additional_information": "Know before you go",
        "voucher_information": "Voucher info"
      }
    ],
    "options": [...],
    "option_texts": [...],
    "conduction_languages": [...]
  }
]
```

## Differences from Simple Text Input

- **Input format**: Tour objects instead of simple strings
- **Prompt structure**: Uses ChatPromptTemplate with system/human messages
- **Data extraction**: Extracts English text from tour.texts array
- **Formatting**: Uses f-string template with tour field placeholders

This matches exactly how curation-ai processes tours for LLM checks!
