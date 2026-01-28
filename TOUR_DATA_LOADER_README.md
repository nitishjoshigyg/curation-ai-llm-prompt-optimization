# Tour Data Loader

This module contains code copied from the `curation-ai` repository to fetch Tour data from Spark and build Tour objects.

## Overview

The `tour_data_loader.py` module provides functions to:
1. Fetch tour data from Spark history tables
2. Aggregate related data (texts, options, option_texts, conduction_languages)
3. Convert Spark DataFrames to JSON/dict format
4. Build Tour objects from the fetched data

## Key Functions

### Main Entry Point

- **`load_data()`** - Main function to load tour data from Spark
  - Can load from samples table (with curation_id) or from existing DataFrame
  - Supports caching to JSON files
  - Returns list of dictionaries representing Tour objects

### Core Fetch Functions

- **`fetch_tour_object_data()`** - Orchestrator that calls all fetch functions
- **`fetch_tour_history()`** - Fetches basic tour fields (master_language_id, cancellation_policy_type, etc.)
- **`fetch_tour_text_history()`** - Fetches and aggregates tour texts into array
- **`fetch_tour_option_history()`** - Fetches and aggregates tour options into array
- **`fetch_tour_option_text_history()`** - Fetches and aggregates option texts into array
- **`fetch_conduction_language_history()`** - Fetches and aggregates conduction languages into array

### Utility Functions

- **`cache_spark_df_as_json()`** - Converts Spark DataFrame to JSON and caches it
- **`get_curation_samples()`** - Fetches samples from Spark delta table
- **`parse_data()`** - Parses JSON rows into Tour objects

### Helper Functions

- **`_fetch_tour_map()`** - Internal function to fetch tour map data
- **`_filter_history_table()`** - Filters history table to get latest records
- **`_operation_tie_breaker_col()`** - Creates tie-breaker column for operations
- **`_latest_field_timestamp()`** - Extracts latest timestamp from field_timestamps
- **`_validate_unique()`** - Validates DataFrame uniqueness
- **`_manual_persist()`** - Manually persists DataFrame to disk

## Usage

### Basic Usage

```python
from pyspark.sql import SparkSession
from tour_data_loader import load_data

spark = SparkSession.builder.getOrCreate()

# Load tours from samples table
tour_data = load_data(
    spark=spark,
    curation_id=123,
    cache_path="/tmp/tour_cache.json"
)

# Each item in tour_data is a dict with Tour fields
for tour_dict in tour_data:
    print(f"Tour ID: {tour_dict['tour_id']}")
    print(f"Category: {tour_dict['category']}")
    print(f"Texts: {len(tour_dict.get('texts', []))}")
```

### Load from DataFrame

```python
from pyspark.sql import SparkSession
from pyspark.sql.functions import current_timestamp
from tour_data_loader import load_data

spark = SparkSession.builder.getOrCreate()

# Create DataFrame with tour_ids
input_df = spark.createDataFrame([
    {"tour_id": 12345, "label_timestamp": current_timestamp()},
    {"tour_id": 67890, "label_timestamp": current_timestamp()},
])

# Load tour data
tour_data = load_data(
    spark=spark,
    input_df=input_df,
    tour_id_col="tour_id",
    reference_timestamp_col="label_timestamp"
)
```

### Create Tour Objects

```python
from tour_data_loader import load_data, parse_data
# Import your Tour model
# from your_models import Tour

spark = SparkSession.builder.getOrCreate()
tour_data = load_data(spark=spark, curation_id=123)

# Parse into Tour objects
tours = []
for tour_dict in parse_data(tour_data, Tour):
    tour_obj = tour_dict['tour']
    tours.append(tour_obj)
```

## Tour Model Structure

The Tour model should be a Pydantic BaseModel with the following fields:

```python
from pydantic import BaseModel
from typing import Optional, Literal, Annotated

class Tour(BaseModel):
    tour_id: int
    master_language_id: int
    cancellation_policy_type: Literal["standard", "custom", "not_cancellable"]
    custom_cancellation_policy: Optional[CustomCancellationPolicy] = None
    guide_type: Optional[Literal["instructor", "host_greeter", "live_tour_guide", "none", "driver"]] = None
    tour_class: Optional[Literal["attraction_ticket", "other", "tour", "hop_on_hop_off", "city_card", "rental", "transfer"]] = None
    category: Literal["attraction_ticket", "city_motorized_tour", "other", "multi_day_trip", "unknown", "day_trip", "city_walking_tour", "hop_on_hop_off", "city_card", "attraction_walking_tour", "transfer", "city_cruise"]
    texts: list[TourText]
    options: list[TourOption]
    option_texts: list[TourOptionText]
    conduction_languages: list[ConductionLanguage]
```

## Configuration

### Table Names

Update these constants in `tour_data_loader.py` to match your environment:

```python
DB__CATALOG__TOUR_HISTORY = "production.db_mirror_dbz.catalog__tour_history"
DB__CATALOG__TOUR_TEXT_HISTORY = "production.db_mirror_dbz.catalog__tour_text_history"
# ... etc
```

### Column Names

Update these constants if your schema differs:

```python
SAMPLE_TOUR_ID_COL = "tour_id"
SAMPLE_LABEL_TIMESTAMP_COL = "label_timestamp"
CURATION_ID_COL = "curation_id"
```

## Dependencies

Required packages:
- `pyspark` - For Spark DataFrame operations
- `pydantic` - For Tour model validation (if creating Tour objects)

## Data Flow

```
Spark Delta Table (samples)
  ↓
get_curation_samples() → DataFrame with tour_ids
  ↓
fetch_tour_object_data() → Joins multiple history tables
  ↓
fetch_tour_history() → Basic tour fields
fetch_tour_text_history() → texts array
fetch_tour_option_history() → options array
fetch_tour_option_text_history() → option_texts array
fetch_conduction_language_history() → conduction_languages array
  ↓
Spark DataFrame with all Tour fields as columns/arrays
  ↓
cache_spark_df_as_json() → list[dict]
  ↓
parse_data() → Tour(**row) → Tour objects
```

## Notes

- The code uses Spark history tables with timestamp-based filtering
- Arrays are created using `f.collect_list()` after grouping by tour_id
- Data is cached at multiple stages for performance
- Validation ensures no duplicates at each step
- The final output is JSON-serializable dicts that can be converted to Tour objects

## Files

- `tour_data_loader.py` - Main module with all functions
- `tour_data_loader_example.py` - Example usage code
- `TOUR_DATA_LOADER_README.md` - This documentation

## Source

Code copied from:
- `/Users/nitish.joshi/Desktop/curation-ai/llm_curation_checks/trainer.py`
- `/Users/nitish.joshi/Desktop/curation-ai/curation_ai_shared/tour_history.py`
- `/Users/nitish.joshi/Desktop/curation-ai/llm_curation_checks/utils.py`
- `/Users/nitish.joshi/Desktop/curation-ai/llm_curation_checks/data/training_samples_tables.py`
