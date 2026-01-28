"""
Example usage of tour_data_loader.py

This shows how to use the tour data loader to fetch Tour objects from Spark.
"""

import logging
from pyspark.sql import SparkSession

# Import the Tour model - you'll need to define this or import from your model package
# from your_models import Tour
# For now, we'll show the structure

from tour_data_loader import (
    load_data,
    fetch_tour_object_data,
    parse_data,
    get_curation_samples,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_load_tours_from_samples():
    """Example: Load tours from curation samples table."""
    spark = SparkSession.builder.getOrCreate()
    
    # Option 1: Load from samples table with curation_id
    curation_id = 123  # Replace with your curation ID
    
    tour_data = load_data(
        spark=spark,
        curation_id=curation_id,
        cache_path="/tmp/tour_data_cache.json",  # Optional caching
    )
    
    logger.info(f"Loaded {len(tour_data)} tour records")
    
    # Each item in tour_data is a dict with Tour fields
    # You can convert to Tour objects using parse_data:
    # for tour_dict in parse_data(tour_data, Tour):
    #     tour_obj = tour_dict['tour']
    #     print(f"Tour ID: {tour_obj.tour_id}")
    
    return tour_data


def example_load_tours_from_dataframe():
    """Example: Load tours from an existing DataFrame."""
    spark = SparkSession.builder.getOrCreate()
    
    # Create a sample DataFrame with tour_ids and timestamps
    from pyspark.sql import Row
    from pyspark.sql.functions import current_timestamp
    
    sample_data = [
        Row(tour_id=12345, label_timestamp=current_timestamp()),
        Row(tour_id=67890, label_timestamp=current_timestamp()),
    ]
    input_df = spark.createDataFrame(sample_data)
    
    # Load tour data
    tour_data = load_data(
        spark=spark,
        input_df=input_df,
        tour_id_col="tour_id",
        reference_timestamp_col="label_timestamp",
    )
    
    logger.info(f"Loaded {len(tour_data)} tour records")
    return tour_data


def example_fetch_tour_object_data_directly():
    """Example: Use fetch_tour_object_data directly for more control."""
    spark = SparkSession.builder.getOrCreate()
    
    # Get samples
    samples_df = get_curation_samples(spark)
    
    # Filter if needed
    filtered_df = samples_df.filter(samples_df.curation_id == 123)
    
    # Fetch tour object data
    tour_df = fetch_tour_object_data(
        spark=spark,
        input_df=filtered_df,
        tour_id_col="tour_id",
        reference_timestamp_col="label_timestamp",
    )
    
    # Convert to list of dicts
    tour_data = [r.asDict() for r in tour_df.collect()]
    
    logger.info(f"Fetched {len(tour_data)} tour records")
    return tour_data


def example_create_tour_objects():
    """
    Example: Create Tour objects from loaded data.
    
    Note: You need to define or import the Tour model class.
    The Tour model should be a Pydantic BaseModel with fields:
    - tour_id: int
    - master_language_id: int
    - cancellation_policy_type: str
    - custom_cancellation_policy: Optional[CustomCancellationPolicy]
    - guide_type: Optional[str]
    - tour_class: Optional[str]
    - category: str
    - texts: list[TourText]
    - options: list[TourOption]
    - option_texts: list[TourOptionText]
    - conduction_languages: list[ConductionLanguage]
    """
    spark = SparkSession.builder.getOrCreate()
    
    # Load data
    tour_data = load_data(spark=spark, curation_id=123)
    
    # Parse into Tour objects
    # Uncomment when you have Tour model defined:
    # from pydantic import ValidationError
    # 
    # tours = []
    # for tour_dict in parse_data(tour_data, Tour):
    #     try:
    #         tour_obj = tour_dict['tour']
    #         tours.append(tour_obj)
    #         logger.info(f"Created Tour object: {tour_obj.tour_id}")
    #     except ValidationError as e:
    #         logger.warning(f"Failed to create Tour object: {e}")
    # 
    # return tours
    
    return tour_data


if __name__ == "__main__":
    # Run examples
    logger.info("Example 1: Load from samples table")
    example_load_tours_from_samples()
    
    logger.info("\nExample 2: Load from DataFrame")
    example_load_tours_from_dataframe()
    
    logger.info("\nExample 3: Direct fetch")
    example_fetch_tour_object_data_directly()
