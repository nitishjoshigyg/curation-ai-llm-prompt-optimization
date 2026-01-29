"""
Test script to fetch tour data for curation_id = 6

This script uses Spark Connect to connect to Databricks from your local machine.

Setup:
1. Set SPARK_REMOTE environment variable:
   export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=<your-token>;x-databricks-cluster-id=<cluster-id>"

2. Or source the .envrc.spark-connect file if you have one:
   source .envrc.spark-connect

3. Install dependencies:
   pip install pyspark delta-spark
"""

import json
import logging
import os
from pyspark.sql import SparkSession

from tour_data_loader import load_data

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_load_tour_data():
    """Test loading tour data for curation_id = 6"""
    
    # Check if SPARK_REMOTE is set (required for Spark Connect)
    if not os.environ.get("SPARK_REMOTE"):
        logger.error(
            "SPARK_REMOTE environment variable not set!\n"
            "Please set it to connect to Databricks:\n"
            'export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=<token>;x-databricks-cluster-id=<cluster-id>"\n'
            "Or source your .envrc.spark-connect file if you have one."
        )
        raise ValueError("SPARK_REMOTE environment variable not set")
    
    logger.info(f"Using Spark Connect: {os.environ.get('SPARK_REMOTE', '')[:50]}...")
    
    # Create SparkSession (will use Spark Connect if SPARK_REMOTE is set)
    logger.info("Creating SparkSession...")
    spark = SparkSession.builder.getOrCreate()
    spark.conf.set("spark.sql.shuffle.partitions", "auto")
    
    try:
        # Load data for curation_id = 6
        logger.info("Loading tour data for curation_id = 6...")
        tour_data = load_data(
            spark=spark,
            curation_id=6,
            cache_path="/tmp/tour_data_curation_6.json",  # Cache the results
        )
        
        logger.info(f"Successfully loaded {len(tour_data)} tour records")
        
        # Display summary
        print("\n" + "="*80)
        print("DATA LOADING SUMMARY")
        print("="*80)
        print(f"Total tours loaded: {len(tour_data)}")
        
        if len(tour_data) > 0:
            # Show first record structure
            print("\n" + "-"*80)
            print("FIRST RECORD STRUCTURE:")
            print("-"*80)
            first_record = tour_data[0]
            
            # Print top-level keys
            print(f"\nTop-level keys: {list(first_record.keys())}")
            
            # Print some key fields
            print("\nKey fields:")
            for key in ['tour_id', 'master_language_id', 'cancellation_policy_type', 
                       'tour_class', 'category', 'guide_type']:
                if key in first_record:
                    value = first_record[key]
                    if isinstance(value, list):
                        print(f"  {key}: {type(value).__name__} with {len(value)} items")
                    else:
                        print(f"  {key}: {value}")
            
            # Print array fields
            print("\nArray fields:")
            for key in ['texts', 'options', 'option_texts', 'conduction_languages']:
                if key in first_record:
                    value = first_record[key]
                    if isinstance(value, list):
                        print(f"  {key}: {len(value)} items")
                        if len(value) > 0:
                            print(f"    First item type: {type(value[0])}")
                            if isinstance(value[0], dict):
                                print(f"    First item keys: {list(value[0].keys())[:10]}...")
                    else:
                        print(f"  {key}: {value}")
            
            # Show full first record (pretty printed)
            print("\n" + "-"*80)
            print("FULL FIRST RECORD (pretty printed):")
            print("-"*80)
            print(json.dumps(first_record, indent=2, default=str)[:2000])  # Limit to first 2000 chars
            if len(json.dumps(first_record, indent=2, default=str)) > 2000:
                print("\n... (truncated)")
            
            # Show sample of tour_ids
            print("\n" + "-"*80)
            print("SAMPLE TOUR IDs:")
            print("-"*80)
            tour_ids = [r.get('tour_id', 'N/A') for r in tour_data[:10]]
            print(f"First 10 tour IDs: {tour_ids}")
            
            # Statistics
            print("\n" + "-"*80)
            print("STATISTICS:")
            print("-"*80)
            
            # Count tours with texts
            tours_with_texts = sum(1 for r in tour_data if r.get('texts') and len(r.get('texts', [])) > 0)
            print(f"Tours with texts: {tours_with_texts} / {len(tour_data)}")
            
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
        
        print("\n" + "="*80)
        print("Test completed successfully!")
        print("="*80)
        print(f"\nData cached at: /tmp/tour_data_curation_6.json")
        print(f"You can inspect the full data by running:")
        print(f"  cat /tmp/tour_data_curation_6.json | python -m json.tool | head -100")
        
        return tour_data
        
    except Exception as e:
        logger.error(f"Error loading tour data: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    test_load_tour_data()
