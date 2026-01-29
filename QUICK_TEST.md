# Quick Test Script for Curation ID = 6

Copy and paste this code into a Databricks notebook cell:

```python
# Import tour_data_loader (make sure it's in your workspace)
from tour_data_loader import load_data
import json
from pyspark.sql import SparkSession

# Get SparkSession
spark = SparkSession.builder.getOrCreate()

# Load data for curation_id = 6
print("Loading tour data for curation_id = 6...")
tour_data = load_data(
    spark=spark,
    curation_id=6,
    cache_path="/dbfs/tmp/tour_data_curation_6.json",
)

print(f"\n✅ Loaded {len(tour_data)} tour records\n")

# Show first record structure
if len(tour_data) > 0:
    print("First record keys:", list(tour_data[0].keys()))
    print("\nFirst record (first 1000 chars):")
    print(json.dumps(tour_data[0], indent=2, default=str)[:1000])
    
    # Show sample tour IDs
    tour_ids = [r.get('tour_id') for r in tour_data[:10]]
    print(f"\nFirst 10 tour IDs: {tour_ids}")
    
    # Quick stats
    print(f"\nTours with texts: {sum(1 for r in tour_data if r.get('texts'))}")
    print(f"Tours with options: {sum(1 for r in tour_data if r.get('options'))}")
```

## Steps:

1. **Upload `tour_data_loader.py` to your Databricks workspace**
   - Go to Workspace → Create → File
   - Upload `tour_data_loader.py`

2. **Create a new notebook** in Databricks

3. **Copy the code above** into a cell

4. **Update the import path** if needed (if you put the file in a subfolder)

5. **Run the cell**

The data will be cached to `/dbfs/tmp/tour_data_curation_6.json` for faster subsequent runs.
