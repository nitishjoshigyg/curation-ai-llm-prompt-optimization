# Databricks notebook source
# MAGIC %md
# MAGIC # Test Tour Data Loader for Curation ID = 6
# MAGIC 
# MAGIC This notebook tests loading tour data for curation_id = 6

# COMMAND ----------

# Import required modules
import json
import logging
from pyspark.sql import SparkSession

# Import tour_data_loader (make sure it's uploaded to your workspace)
# Update the path if needed
import sys
# sys.path.append('/Workspace/path/to/tour_data_loader')  # Uncomment and update if needed

from tour_data_loader import load_data

# COMMAND ----------

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Tour Data for Curation ID = 6

# COMMAND ----------

# Get SparkSession
spark = SparkSession.builder.getOrCreate()
spark.conf.set("spark.sql.shuffle.partitions", "auto")

# COMMAND ----------

# Load data for curation_id = 6
logger.info("Loading tour data for curation_id = 6...")

try:
    tour_data = load_data(
        spark=spark,
        curation_id=6,
        cache_path="/dbfs/tmp/tour_data_curation_6.json",  # Cache in DBFS
    )
    
    print(f"\n{'='*80}")
    print(f"SUCCESS: Loaded {len(tour_data)} tour records")
    print(f"{'='*80}\n")
    
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
    raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display Data Structure

# COMMAND ----------

if len(tour_data) > 0:
    first_record = tour_data[0]
    
    print("="*80)
    print("FIRST RECORD STRUCTURE")
    print("="*80)
    print(f"\nTop-level keys: {list(first_record.keys())}\n")
    
    # Key fields
    print("Key fields:")
    for key in ['tour_id', 'master_language_id', 'cancellation_policy_type', 
               'tour_class', 'category', 'guide_type']:
        if key in first_record:
            value = first_record[key]
            print(f"  {key}: {value}")
    
    # Array fields
    print("\nArray fields:")
    for key in ['texts', 'options', 'option_texts', 'conduction_languages']:
        if key in first_record:
            value = first_record[key]
            if isinstance(value, list):
                print(f"  {key}: {len(value)} items")
                if len(value) > 0 and isinstance(value[0], dict):
                    print(f"    First item keys: {list(value[0].keys())[:5]}...")
            else:
                print(f"  {key}: {value}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display Full First Record

# COMMAND ----------

if len(tour_data) > 0:
    print("="*80)
    print("FULL FIRST RECORD (JSON)")
    print("="*80)
    print(json.dumps(tour_data[0], indent=2, default=str))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Sample Tour IDs

# COMMAND ----------

tour_ids = [r.get('tour_id', 'N/A') for r in tour_data[:20]]
print(f"First 20 tour IDs: {tour_ids}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Statistics

# COMMAND ----------

print("="*80)
print("STATISTICS")
print("="*80)

# Count tours with texts
tours_with_texts = sum(1 for r in tour_data if r.get('texts') and len(r.get('texts', [])) > 0)
print(f"\nTours with texts: {tours_with_texts} / {len(tour_data)}")

# Count tours with options
tours_with_options = sum(1 for r in tour_data if r.get('options') and len(r.get('options', [])) > 0)
print(f"Tours with options: {tours_with_options} / {len(tour_data)}")

# Count tours with option_texts
tours_with_option_texts = sum(1 for r in tour_data if r.get('option_texts') and len(r.get('option_texts', [])) > 0)
print(f"Tours with option_texts: {tours_with_option_texts} / {len(tour_data)}")

# Count tours with conduction_languages
tours_with_conduction = sum(1 for r in tour_data if r.get('conduction_languages') and len(r.get('conduction_languages', [])) > 0)
print(f"Tours with conduction_languages: {tours_with_conduction} / {len(tour_data)}")

# Category distribution
categories = {}
for r in tour_data:
    cat = r.get('category', 'unknown')
    categories[cat] = categories.get(cat, 0) + 1

print("\nCategory distribution:")
for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
    print(f"  {cat}: {count}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Display as DataFrame (for easier viewing)

# COMMAND ----------

# Convert to DataFrame for easier viewing
from pyspark.sql import Row

# Create a simplified view
rows = []
for r in tour_data[:10]:  # First 10 records
    rows.append(Row(
        tour_id=r.get('tour_id'),
        category=r.get('category'),
        tour_class=r.get('tour_class'),
        num_texts=len(r.get('texts', [])),
        num_options=len(r.get('options', [])),
        num_option_texts=len(r.get('option_texts', [])),
    ))

if rows:
    df = spark.createDataFrame(rows)
    display(df)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary
# MAGIC 
# MAGIC Data has been loaded and cached to: `/dbfs/tmp/tour_data_curation_6.json`
# MAGIC 
# MAGIC You can access the cached data later by:
# MAGIC ```python
# MAGIC import json
# MAGIC with open('/dbfs/tmp/tour_data_curation_6.json', 'r') as f:
# MAGIC     tour_data = json.load(f)
# MAGIC ```
