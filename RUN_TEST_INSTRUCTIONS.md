# Instructions to Run Test for Curation ID = 6

## Option 1: Run in Databricks (Recommended)

Since this code requires Spark, the best way to test it is in a Databricks environment:

1. **Upload files to Databricks:**
   - Upload `tour_data_loader.py` to your Databricks workspace
   - Upload `test_tour_loader_databricks.py` (or copy the code below)

2. **Create a new Databricks notebook** and run:

```python
# Import the module
import sys
sys.path.append('/Workspace/path/to/your/files')  # Update path

import json
import logging
from pyspark.sql import SparkSession
from tour_data_loader import load_data

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get SparkSession
spark = SparkSession.builder.getOrCreate()
spark.conf.set("spark.sql.shuffle.partitions", "auto")

# Load data for curation_id = 6
logger.info("Loading tour data for curation_id = 6...")
tour_data = load_data(
    spark=spark,
    curation_id=6,
    cache_path="/dbfs/tmp/tour_data_curation_6.json",
)

print(f"\nLoaded {len(tour_data)} tour records")

# Display first record
if len(tour_data) > 0:
    print("\nFirst record keys:", list(tour_data[0].keys()))
    print("\nFirst record (pretty printed):")
    print(json.dumps(tour_data[0], indent=2, default=str)[:2000])
    
    # Show some statistics
    print(f"\nTours with texts: {sum(1 for r in tour_data if r.get('texts'))}")
    print(f"Tours with options: {sum(1 for r in tour_data if r.get('options'))}")
    
    # Show tour IDs
    tour_ids = [r.get('tour_id') for r in tour_data[:10]]
    print(f"\nFirst 10 tour IDs: {tour_ids}")
```

## Option 2: Install PySpark Locally

If you want to test locally, you'll need to install PySpark:

```bash
pip install pyspark
```

Then run:
```bash
python test_tour_loader.py
```

**Note:** You'll also need access to the Spark tables from your local machine, which may require VPN or other network configuration.

## Option 3: Quick Test - Check if Data Exists

You can also quickly check if the curation samples exist:

```python
from pyspark.sql import SparkSession
from tour_data_loader import get_curation_samples

spark = SparkSession.builder.getOrCreate()

# Check samples for curation_id = 6
samples = get_curation_samples(spark)
samples_for_6 = samples.filter(samples.curation_id == 6)

print(f"Number of samples for curation_id = 6: {samples_for_6.count()}")
samples_for_6.select("tour_id", "curation_id").show(10)
```

## Expected Output

When running successfully, you should see:
- Number of tours loaded
- Structure of the first record
- Statistics about texts, options, etc.
- Sample tour IDs
- Category distribution

The data will be cached to `/dbfs/tmp/tour_data_curation_6.json` (in Databricks) or `/tmp/tour_data_curation_6.json` (locally).
