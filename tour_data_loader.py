"""
Tour Data Loader from Spark
Copied from curation-ai repository to build Tour objects from Spark data.

This module contains functions to fetch tour data from Spark history tables
and convert them into Tour objects.
"""

import json
import logging
import os
import tempfile
from itertools import chain
from typing import Optional

import pyspark.sql.functions as f
import pyspark.sql.types as t
from pyspark.sql import Column, DataFrame, SparkSession, Window

# Constants for table names - adapt these to your environment
DEFAULT_TOUR_ID_COL: str = "tour_id"
DEFAULT_REFERENCE_TIMESTAMP_COL: str = "reference_timestamp"

DB__CATALOG__TOUR_HISTORY: str = "production.db_mirror_dbz.catalog__tour_history"
DB__CATALOG__TOUR_TEXT_HISTORY: str = (
    "production.db_mirror_dbz.catalog__tour_text_history"
)
DB__CATALOG__TOUR_TEXT_AUTO: str = "production.db_mirror_dbz.catalog__tour_text_auto"
DB__CATALOG__TOUR_TEXT_AUTO_HISTORY: str = (
    "production.db_mirror_dbz.catalog__tour_text_auto_history"
)
DB__CATALOG__TOUR_OPTION_HISTORY: str = (
    "production.db_mirror_dbz.catalog__tour_option_history"
)
DB__CATALOG__TOUR_OPTION_TEXT_HISTORY: str = (
    "production.db_mirror_dbz.catalog__tour_option_text_history"
)
DB__CATALOG__TOUR_OPTION_TEXT_AUTO_HISTORY: str = (
    "production.db_mirror_dbz.catalog__tour_option_text_auto_history"
)
DB__CATALOG__CONDUCTION_LANGUAGE_HISTORY: str = (
    "production.db_mirror_dbz.catalog__conduction_language_history"
)

# Column names - adapt these to match your schema
SAMPLE_TOUR_ID_COL: str = "tour_id"
SAMPLE_LABEL_TIMESTAMP_COL: str = "label_timestamp"
CURATION_ID_COL: str = "curation_id"

logger = logging.getLogger(__name__)


# ============================================================================
# Helper Functions
# ============================================================================

def _assert_columns_contained(
    requested_columns: list[str], available_columns: list[str]
) -> None:
    """Assert that all requested columns are available."""
    _set_requested = set(requested_columns)
    _set_available = set(available_columns)
    if _set_requested.issubset(_set_available):
        return None
    else:
        raise AssertionError(f"{_set_requested} not in {_set_available}")


def _filter_history_table(
    input_df: DataFrame,
    partition_by: list[Column | str],
    order_by: list[Column | str],
    filter_conditions: list[str | Column] | None = None,
    drop_columns: list[str] | None = None,
) -> DataFrame:
    """Filter history table to get the latest record per partition."""
    response_df = (
        input_df.withColumn(
            "__rank",
            f.row_number().over(Window.partitionBy(*partition_by).orderBy(*order_by)),
        )
        .filter((f.col("__rank") == 1))
        .drop("__rank")
    )
    if filter_conditions is None:
        filter_conditions = []
    for filter_condition in filter_conditions:
        response_df = response_df.filter(filter_condition)
    if drop_columns is not None:
        for drop_col in drop_columns:
            response_df = response_df.drop(drop_col)
    return response_df


def _operation_tie_breaker_col(operation_col: str) -> Column:
    """Create a tie-breaker column based on operation type."""
    return (
        f.when(f.col(operation_col) == "backfill", f.lit(1))
        .when(f.col(operation_col) == "u", f.lit(2))
        .when(f.col(operation_col) == "c", f.lit(3))
        .when(f.col(operation_col) == "d", f.lit(10))
    )


def _latest_field_timestamp(field_timestamps_col: str = "field_timestamps") -> Column:
    """Extract the latest timestamp from a field_timestamps map."""
    return f.array_max(
        f.map_values(f.from_json(field_timestamps_col, "MAP<STRING,TIMESTAMP>"))
    )


def _validate_unique(df: DataFrame, columns: list[str | Column], df_name: str) -> None:
    """Validate that the DataFrame has unique rows for the given columns."""
    _total = df.select(*columns).count()
    _unique = df.select(*columns).distinct().count()
    if _total != _unique:
        raise AssertionError(f"{df_name} contains duplicates; {_total=} != {_unique=}")


def _manual_persist(spark: SparkSession, df: DataFrame, path: str) -> DataFrame:
    """Manually persist a DataFrame to disk and reload it."""
    df.write.mode("overwrite").parquet(path)
    return spark.read.parquet(path)


# ============================================================================
# Core Fetch Functions
# ============================================================================

def _fetch_tour_map(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    validate_duplicates: bool = True,
) -> DataFrame:
    """Fetch tour map data from tour history table."""
    if columns is None:
        columns = []

    compare_timestamp_col: str = "__catalog_update_timestamp"
    operation_col: str = "__catalog_operation"
    tie_breaker_col: str = "__catalog_tie_breaker"

    tour_map = (
        spark.table(DB__CATALOG__TOUR_HISTORY)
        .select(
            f.col("id").alias(tour_id_col),
            f.col("operation").alias(operation_col),
            f.col("update_timestamp").alias(compare_timestamp_col),
            _operation_tie_breaker_col(operation_col).alias(tie_breaker_col),
            *columns,
        )
        .join(
            input_df.select(tour_id_col, reference_timestamp_col).distinct(),
            on=tour_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )
    tour_map = _filter_history_table(
        tour_map,
        partition_by=[tour_id_col, reference_timestamp_col],
        order_by=[
            f.col(compare_timestamp_col).desc(),
            f.col(tie_breaker_col).asc(),
        ],
        filter_conditions=[f.col(operation_col) != "d"],
        drop_columns=[
            operation_col,
            compare_timestamp_col,
            tie_breaker_col,
        ],
    )

    if validate_duplicates:
        tour_map = tour_map.cache()
        _validate_unique(
            tour_map, [tour_id_col, reference_timestamp_col], "Tour history"
        )

    return tour_map


def fetch_tour_history(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    validate_duplicates: bool = True,
) -> DataFrame:
    """Fetch basic tour history data (master_language_id, cancellation_policy_type, etc.)."""
    input_df = input_df.cache()
    if columns is None:
        columns = [
            "master_language_id",
            "cancellation_policy_type",
            "custom_cancellation_policy",
            "tour_class",
            "category",
            "guide_type",
        ]
    tour_history_table = spark.table(DB__CATALOG__TOUR_HISTORY)
    _assert_columns_contained(columns, tour_history_table.columns)
    _assert_columns_contained([tour_id_col, reference_timestamp_col], input_df.columns)

    tour_map = _fetch_tour_map(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        columns=columns,
        validate_duplicates=validate_duplicates,
    )
    return input_df.join(
        tour_map, on=[tour_id_col, reference_timestamp_col], how="left"
    )


def fetch_tour_text_history(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    language_id_col: str = "language_id",
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    extra_language_ids: tuple[int, ...] | None = (29,),
    output_col: str = "texts",
    source_col: str = "text_source",
    validate_duplicates: bool = True,
) -> DataFrame:
    """Fetch tour text history and aggregate into texts array."""
    input_df = input_df.cache()
    if columns is None:
        columns = [
            "title",
            "description",
            "short_description",
            "additional_information",
            "voucher_information",
            "highlights",
            "inclusions",
            "exclusions",
            "slug",
        ]
    tour_text_history_table = spark.table(DB__CATALOG__TOUR_TEXT_HISTORY)
    _assert_columns_contained(columns, tour_text_history_table.columns)
    tour_text_auto_history_table = spark.table(DB__CATALOG__TOUR_TEXT_AUTO_HISTORY)
    _assert_columns_contained(columns, tour_text_auto_history_table.columns)
    _assert_columns_contained([tour_id_col, reference_timestamp_col], input_df.columns)

    master_language_id_col = "master_language_id"

    compare_timestamp_col = "__catalog_update_timestamp"
    operation_col = "__catalog_operation"
    field_timestamp_tiebreaker_col = "__catalog_field_timestamps_tiebreaker_col"
    unique_id_tiebreaker_col = "__catalog_unique_id_tiebreaker_col"
    source_tiebreaker_col = "__source_tiebreaker_col"

    timestamp_tiebreaker_col = "binlog_timestamp"

    shared_columns = [
        f.col("tour_id").alias(tour_id_col),
        f.col("operation").alias(operation_col),
        f.col("update_timestamp").alias(compare_timestamp_col),
        f.col("language_id").alias(language_id_col),
        _latest_field_timestamp("field_timestamps").alias(
            field_timestamp_tiebreaker_col
        ),
        f.col("id").alias(unique_id_tiebreaker_col),
        timestamp_tiebreaker_col,
    ] + columns

    tour_text_map = (
        tour_text_history_table.select(
            f.lit("manual_translation").alias(source_col),
            f.lit(0).alias(source_tiebreaker_col),
            *shared_columns,
        )
        .join(
            input_df.select(tour_id_col, reference_timestamp_col).distinct(),
            on=tour_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )

    tour_text_auto_history_map = (
        tour_text_auto_history_table.select(
            f.lit("auto_translation").alias(source_col),
            f.lit(1).alias(source_tiebreaker_col),
            *shared_columns,
        )
        .join(
            input_df.select(tour_id_col, reference_timestamp_col).distinct(),
            on=tour_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )

    tour_text_map = tour_text_map.unionByName(tour_text_auto_history_map)

    if extra_language_ids is not None:
        tour_master_language_id_map = _fetch_tour_map(
            spark,
            input_df,
            columns=[master_language_id_col],
            tour_id_col=tour_id_col,
            reference_timestamp_col=reference_timestamp_col,
            validate_duplicates=validate_duplicates,
        ).select(tour_id_col, reference_timestamp_col, master_language_id_col)

        tour_text_map = (
            tour_text_map.join(
                tour_master_language_id_map,
                on=[tour_id_col, reference_timestamp_col],
                how="left",
            )
            .withColumn(
                master_language_id_col,
                f.array_union(
                    f.array([f.lit(language_id) for language_id in extra_language_ids]),
                    f.array(f.col(master_language_id_col)),
                ),
            )
            .filter(
                f.array_contains(f.col(master_language_id_col), f.col(language_id_col))
            )
            .drop(master_language_id_col)
        )

    tour_text_map = _filter_history_table(
        tour_text_map,
        partition_by=[tour_id_col, language_id_col, reference_timestamp_col],
        order_by=[
            f.col(source_tiebreaker_col).asc(),
            f.col(compare_timestamp_col).desc(),
            f.col(field_timestamp_tiebreaker_col).desc(),
            f.col(unique_id_tiebreaker_col).desc(),
            f.col(timestamp_tiebreaker_col).desc(),
        ],
        filter_conditions=[f.col(operation_col) != "d"],
        drop_columns=[
            operation_col,
            compare_timestamp_col,
            field_timestamp_tiebreaker_col,
            unique_id_tiebreaker_col,
            source_tiebreaker_col,
            timestamp_tiebreaker_col,
        ],
    )

    if validate_duplicates:
        tour_text_map = tour_text_map.cache()
        _validate_unique(
            tour_text_map,
            [tour_id_col, language_id_col, reference_timestamp_col],
            "Tour text history",
        )

    tour_text_map = (
        tour_text_map.withColumn(
            "__tour_text",
            f.create_map(
                *chain(
                    *[
                        [f.lit(c), f.col(c).cast(t.StringType())]
                        for c in columns + [tour_id_col, language_id_col, source_col]
                    ]
                )
            ),
        )
        .groupBy(tour_id_col, reference_timestamp_col)
        .agg(f.collect_list("__tour_text").alias(output_col))
    )

    return input_df.join(
        tour_text_map, on=[tour_id_col, reference_timestamp_col], how="left"
    )


def _fetch_tour_option_map(
    tour_option_history_table: DataFrame,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    tour_option_id_col: str = "tour_option_id",
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    validate_duplicates: bool = True,
) -> DataFrame:
    """Fetch tour option map from tour option history table."""
    input_df = input_df.cache()
    if columns is None:
        columns = []

    compare_timestamp_col = "__catalog_update_timestamp"
    operation_col = "__catalog_operation"
    status_col = "__catalog_status"
    tie_breaker_col = "__catalog_tie_breaker"

    tour_option_map = (
        tour_option_history_table.select(
            f.col("id").alias(tour_option_id_col),
            f.col("tour_id").alias(tour_id_col),
            f.col("operation").alias(operation_col),
            f.col("update_timestamp").alias(compare_timestamp_col),
            f.col("status").alias(status_col),
            _operation_tie_breaker_col(operation_col).alias(tie_breaker_col),
            *columns,
        )
        .join(
            input_df.select(tour_id_col, reference_timestamp_col).distinct(),
            on=tour_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )

    tour_option_map = _filter_history_table(
        tour_option_map,
        partition_by=[tour_id_col, tour_option_id_col, reference_timestamp_col],
        order_by=[
            f.col(compare_timestamp_col).desc(),
            f.col(tie_breaker_col).asc(),
        ],
        filter_conditions=[
            (f.col(operation_col) != "d") & f.col(status_col).isin(["active", "check"])
        ],
        drop_columns=[
            operation_col,
            compare_timestamp_col,
            status_col,
            tie_breaker_col,
        ],
    )

    if validate_duplicates:
        tour_option_map = tour_option_map.cache()
        _validate_unique(
            tour_option_map,
            [tour_id_col, tour_option_id_col, reference_timestamp_col],
            "Tour option history",
        )
    return tour_option_map


def fetch_tour_option_history(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    tour_option_id_col: str = "tour_option_id",
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    validate_duplicates: bool = True,
    output_col: str = "options",
    pricing_category_class_col: str = "pricing_category_class",
) -> DataFrame:
    """Fetch tour option history and aggregate into options array."""
    input_df = input_df.cache()
    if columns is None:
        columns = [
            "starting_place_type",
            "drop_off_type",
            "duration",
            "duration_unit",
            "validity",
            "validity_unit",
            "is_private",
            "group_size_min",
            "group_size_max",
        ]

    tour_option_history_table = spark.table(DB__CATALOG__TOUR_OPTION_HISTORY)
    _assert_columns_contained(columns, tour_option_history_table.columns)
    _assert_columns_contained([tour_id_col, reference_timestamp_col], input_df.columns)

    tour_option_map = _fetch_tour_option_map(
        tour_option_history_table,
        input_df,
        tour_id_col=tour_id_col,
        tour_option_id_col=tour_option_id_col,
        reference_timestamp_col=reference_timestamp_col,
        columns=columns,
        validate_duplicates=validate_duplicates,
    )

    tour_option_map = tour_option_map.withColumn(
        pricing_category_class_col, f.lit("deprecated")
    )

    tour_option_map = (
        tour_option_map.withColumn(
            "__tour_option",
            f.create_map(
                *chain(
                    *[
                        [f.lit(c), f.col(c).cast(t.StringType())]
                        for c in columns
                        + [tour_id_col, tour_option_id_col, pricing_category_class_col]
                    ]
                )
            ),
        )
        .groupBy(tour_id_col, reference_timestamp_col)
        .agg(f.collect_list("__tour_option").alias(output_col))
    )

    return input_df.join(
        tour_option_map, on=[tour_id_col, reference_timestamp_col], how="left"
    )


def fetch_tour_option_text_history(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    tour_option_id_col: str = "tour_option_id",
    language_id_col: str = "language_id",
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    extra_language_ids: tuple[int, ...] | None = (29,),
    validate_duplicates: bool = True,
    output_col: str = "option_texts",
    source_col: str = "text_source",
) -> DataFrame:
    """Fetch tour option text history and aggregate into option_texts array."""
    input_df = input_df.cache()
    if columns is None:
        columns = [
            "title",
            "description",
            "pick_up_description",
            "meeting_point_description",
            "drop_off_description",
        ]

    tour_option_text_history_table = spark.table(DB__CATALOG__TOUR_OPTION_TEXT_HISTORY)
    _assert_columns_contained(columns, tour_option_text_history_table.columns)
    tour_option_text_auto_table_history = spark.table(
        DB__CATALOG__TOUR_OPTION_TEXT_AUTO_HISTORY
    )
    _assert_columns_contained(columns, tour_option_text_auto_table_history.columns)
    _assert_columns_contained([tour_id_col, reference_timestamp_col], input_df.columns)

    tour_option_text_auto_table_history = _filter_history_table(
        tour_option_text_auto_table_history,
        partition_by=["tour_option_id", "language_id"],
        order_by=[f.col("binlog_timestamp").desc()],
    )

    master_language_id_col = "master_language_id"
    compare_timestamp_col = "__catalog_update_timestamp"
    operation_tie_breaker_col = "__catalog_operation_tie_breaker"
    field_timestamps_tie_breaker_col = "__catalog__field_timestamps_tie_breaker"
    unique_id_tie_breaker_col = "__catalog__unique_id_tie_breaker"
    operation_col = "__catalog_operation"
    source_tiebreaker_col = "__catalog__source_tiebreaker"

    # Dedicated computes don't support self-joins on tables in unity catalog.
    # Filter to only relevant tour_ids before persisting to avoid wasteful storage
    tmp_dir = f"dbfs:{tempfile.TemporaryDirectory().name}"
    relevant_tour_ids = input_df.select(tour_id_col).distinct()
    filtered_tour_option_history = spark.table(DB__CATALOG__TOUR_OPTION_HISTORY).join(
        relevant_tour_ids, on=tour_id_col, how="inner"
    )
    _tour_option_history = _manual_persist(spark, filtered_tour_option_history, tmp_dir)

    tour_option_map = _fetch_tour_option_map(
        _tour_option_history,
        input_df,
        tour_id_col=tour_id_col,
        tour_option_id_col=tour_option_id_col,
        reference_timestamp_col=reference_timestamp_col,
        columns=[],
        validate_duplicates=validate_duplicates,
    )

    shared_columns = [
        f.col("tour_option_id").alias(tour_option_id_col),
        f.col("language_id").alias(language_id_col),
        f.col("operation").alias(operation_col),
        f.col("update_timestamp").alias(compare_timestamp_col),
        _latest_field_timestamp("field_timestamps").alias(
            field_timestamps_tie_breaker_col
        ),
        _operation_tie_breaker_col(operation_col).alias(operation_tie_breaker_col),
        f.col("id").alias(unique_id_tie_breaker_col),
    ] + columns

    tour_option_text_map = (
        tour_option_text_history_table.select(
            f.lit("manual_translation").alias(source_col),
            f.lit(0).alias(source_tiebreaker_col),
            *shared_columns,
        )
        .join(
            tour_option_map.select(
                tour_id_col,
                tour_option_id_col,
                reference_timestamp_col,
            ).distinct(),
            on=tour_option_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )

    tour_option_text_auto_map = (
        tour_option_text_auto_table_history.select(
            f.lit("auto_translation").alias(source_col),
            f.lit(1).alias(source_tiebreaker_col),
            *shared_columns,
        )
        .join(
            tour_option_map.select(
                tour_id_col,
                tour_option_id_col,
                reference_timestamp_col,
            ).distinct(),
            on=tour_option_id_col,
            how="inner",
        )
        .filter(f.col(operation_col) != "d")
    )

    tour_option_text_map = tour_option_text_map.unionByName(tour_option_text_auto_map)

    if extra_language_ids is not None:
        tour_master_language_id_map = _fetch_tour_map(
            spark,
            input_df,
            columns=[master_language_id_col],
            tour_id_col=tour_id_col,
            reference_timestamp_col=reference_timestamp_col,
            validate_duplicates=validate_duplicates,
        ).select(tour_id_col, reference_timestamp_col, master_language_id_col)
        tour_option_text_map = (
            tour_option_text_map.join(
                tour_master_language_id_map,
                on=[tour_id_col, reference_timestamp_col],
                how="left",
            )
            .withColumn(
                master_language_id_col,
                f.array_union(
                    f.array(
                        *[f.lit(language_id) for language_id in extra_language_ids]
                    ),
                    f.array(f.col(master_language_id_col)),
                ),
            )
            .filter(
                f.array_contains(f.col(master_language_id_col), f.col(language_id_col))
            )
            .drop(master_language_id_col)
        )

    tour_option_text_map = _filter_history_table(
        tour_option_text_map,
        partition_by=[
            tour_id_col,
            tour_option_id_col,
            language_id_col,
            reference_timestamp_col,
        ],
        order_by=[
            f.col(source_tiebreaker_col).asc(),
            f.col(compare_timestamp_col).desc(),
            f.col(field_timestamps_tie_breaker_col).desc(),
            f.col(operation_tie_breaker_col).asc(),
            f.col(unique_id_tie_breaker_col).desc(),
        ],
        filter_conditions=[f.col(operation_col) != "d"],
        drop_columns=[
            operation_col,
            compare_timestamp_col,
            field_timestamps_tie_breaker_col,
            operation_tie_breaker_col,
            unique_id_tie_breaker_col,
            source_tiebreaker_col,
        ],
    )

    if validate_duplicates:
        tour_option_text_map = tour_option_text_map.cache()
        _validate_unique(
            tour_option_text_map,
            [tour_id_col, tour_option_id_col, language_id_col, reference_timestamp_col],
            "Tour option text history",
        )

    tour_option_text_map = (
        tour_option_text_map.withColumn(
            "__tour_option_text",
            f.create_map(
                *chain(
                    *[
                        [f.lit(c), f.col(c).cast(t.StringType())]
                        for c in columns
                        + [tour_id_col, tour_option_id_col, language_id_col, source_col]
                    ]
                )
            ),
        )
        .groupBy(tour_id_col, reference_timestamp_col)
        .agg(f.collect_list("__tour_option_text").alias(output_col))
    )

    return input_df.join(
        tour_option_text_map, on=[tour_id_col, reference_timestamp_col], how="left"
    )


def fetch_conduction_language_history(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    tour_option_id_col: str = "tour_option_id",
    language_id_col: str = "language_id",
    type_col: str = "type",
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    columns: list[str] | None = None,
    validate_duplicates: bool = True,
    output_col: str = "conduction_languages",
) -> DataFrame:
    """Fetch conduction language history and aggregate into conduction_languages array."""
    input_df = input_df.cache()
    if columns is None:
        columns = []

    conduction_language_history_table = spark.table(
        DB__CATALOG__CONDUCTION_LANGUAGE_HISTORY
    )
    _assert_columns_contained(columns, conduction_language_history_table.columns)
    _assert_columns_contained([tour_id_col, reference_timestamp_col], input_df.columns)

    compare_timestamp_col = "__catalog_update_timestamp"
    operation_col = "__catalog_operation"
    operation_tie_breaker_col = "__catalog_operation_tie_breaker"
    unique_id_tie_breaker_col = "__catalog__unique_id_tie_breaker"

    tour_option_map = _fetch_tour_option_map(
        spark.table(DB__CATALOG__TOUR_OPTION_HISTORY),
        input_df,
        tour_id_col=tour_id_col,
        tour_option_id_col=tour_option_id_col,
        reference_timestamp_col=reference_timestamp_col,
        columns=[],
        validate_duplicates=validate_duplicates,
    )

    conduction_language_map = (
        conduction_language_history_table.select(
            f.col("tour_option_id").alias(tour_option_id_col),
            f.col("language_id").alias(language_id_col),
            f.col("type").alias(type_col),
            f.col("operation").alias(operation_col),
            f.col("update_timestamp").alias(compare_timestamp_col),
            _operation_tie_breaker_col(operation_col).alias(operation_tie_breaker_col),
            f.col("id").alias(unique_id_tie_breaker_col),
            *columns,
        )
        .join(
            tour_option_map.select(
                tour_id_col, tour_option_id_col, reference_timestamp_col
            ).distinct(),
            on=tour_option_id_col,
            how="inner",
        )
        .filter(f.col(compare_timestamp_col) <= f.col(reference_timestamp_col))
    )

    conduction_language_map = _filter_history_table(
        conduction_language_map,
        partition_by=[
            tour_id_col,
            tour_option_id_col,
            language_id_col,
            type_col,
            reference_timestamp_col,
        ],
        order_by=[
            f.col(compare_timestamp_col).desc(),
            f.col(operation_tie_breaker_col).asc(),
            f.col(unique_id_tie_breaker_col).desc(),
        ],
        filter_conditions=[f.col(operation_col) != "d"],
        drop_columns=[
            operation_col,
            compare_timestamp_col,
            operation_tie_breaker_col,
            unique_id_tie_breaker_col,
        ],
    )

    if validate_duplicates:
        conduction_language_map = conduction_language_map.cache()
        _validate_unique(
            conduction_language_map,
            [
                tour_id_col,
                tour_option_id_col,
                language_id_col,
                type_col,
                reference_timestamp_col,
            ],
            "Conduction language history",
        )

    conduction_language_map = (
        conduction_language_map.withColumn(
            "__conduction_language",
            f.create_map(
                *chain(
                    *[
                        [f.lit(c), f.col(c).cast(t.StringType())]
                        for c in columns
                        + [tour_id_col, tour_option_id_col, language_id_col, type_col]
                    ]
                )
            ),
        )
        .groupBy(tour_id_col, reference_timestamp_col)
        .agg(f.collect_list("__conduction_language").alias(output_col))
    )

    return input_df.join(
        conduction_language_map, on=[tour_id_col, reference_timestamp_col], how="left"
    )


def fetch_tour_object_data(
    spark: SparkSession,
    input_df: DataFrame,
    tour_id_col: str = DEFAULT_TOUR_ID_COL,
    reference_timestamp_col: str = DEFAULT_REFERENCE_TIMESTAMP_COL,
    extra_language_ids: tuple[int, ...] | None = (29,),
    validate_duplicates: bool = True,
) -> DataFrame:
    """
    Main orchestrator function to fetch all tour-related data and build Tour objects.
    
    This function calls all the individual fetch functions in sequence to build
    a complete DataFrame with all Tour fields.
    """
    tmp_dir = f"dbfs:{tempfile.TemporaryDirectory().name}"

    input_df = input_df.cache()
    input_df = fetch_tour_history(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        validate_duplicates=validate_duplicates,
    )
    input_df = _manual_persist(spark, input_df, tmp_dir)

    input_df = fetch_tour_text_history(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        extra_language_ids=extra_language_ids,
        validate_duplicates=validate_duplicates,
    )
    input_df = _manual_persist(spark, input_df, tmp_dir)

    input_df = fetch_tour_option_history(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        validate_duplicates=validate_duplicates,
    )
    input_df = _manual_persist(spark, input_df, tmp_dir)

    input_df = fetch_tour_option_text_history(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        extra_language_ids=extra_language_ids,
        validate_duplicates=validate_duplicates,
    )
    input_df = _manual_persist(spark, input_df, tmp_dir)

    input_df = fetch_conduction_language_history(
        spark,
        input_df,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        validate_duplicates=validate_duplicates,
    )
    input_df = _manual_persist(spark, input_df, tmp_dir)

    return input_df


# ============================================================================
# Utility Functions
# ============================================================================

def cache_spark_df_as_json(df: DataFrame, cache_path: str) -> list[dict]:
    """
    Convert Spark DataFrame to JSON and cache it.
    
    Args:
        df: Spark DataFrame to convert
        cache_path: Path to cache file
        
    Returns:
        List of dictionaries representing DataFrame rows
    """
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    if not os.path.exists(cache_path):
        _rows = [r.asDict() for r in df.collect()]
        with open(cache_path, "w") as file_:
            json.dump(_rows, file_, indent=2, default=str)
    with open(cache_path, "r") as file_:
        data = json.load(file_)
    return data


def get_curation_samples(
    spark: SparkSession,
    table_name: str = "production.curation_ai.dim_curation_check_sample_labels_history",
    curation_id_col: str = CURATION_ID_COL,
    tour_id_col: str = SAMPLE_TOUR_ID_COL,
    update_timestamp_col: str = "update_timestamp",
    operation_col: str = "operation",
) -> DataFrame:
    """
    Fetch curation samples from Spark delta table.
    
    This is a simplified version - adapt the table name and column names
    to match your actual schema.
    
    Args:
        spark: SparkSession
        table_name: Name of the delta table containing samples
        curation_id_col: Column name for curation ID
        tour_id_col: Column name for tour ID
        update_timestamp_col: Column name for update timestamp
        operation_col: Column name for operation type
        
    Returns:
        DataFrame with unique samples
    """
    result_df = (
        spark.table(table_name)
        .withColumn(
            "__rank",
            f.rank().over(
                Window.partitionBy(curation_id_col, tour_id_col).orderBy(
                    f.col(update_timestamp_col).desc()
                )
            ),
        )
        .filter((f.col("__rank") == 1) & (f.col(operation_col) != "d"))
        .drop("__rank")
    )
    if (
        result_df.count()
        != result_df.select(curation_id_col, tour_id_col).distinct().count()
    ):
        raise AssertionError(
            "Encountered non-unique samples! Please inspect and fix database!"
        )
    return result_df


def parse_data(rows: list[dict], Tour: type) -> list[dict]:
    """
    Parse rows from JSON into Tour objects.
    
    Args:
        rows: List of dictionaries from cached JSON
        Tour: Tour model class (Pydantic BaseModel)
        
    Yields:
        Dictionary with tour_id and Tour object, plus any other fields
    """
    from pydantic import ValidationError
    
    for row in rows:
        try:
            data = Tour(**row)
        except ValidationError:
            logger.warning("Invalid datapoint: %s", str(row))
            continue
        yield {
            SAMPLE_TOUR_ID_COL: row[SAMPLE_TOUR_ID_COL],
            "tour": data,
        } | {
            col: value
            for col, value in row.items()
            if col not in Tour.model_fields
        }


# ============================================================================
# Main Load Data Function
# ============================================================================

def load_data(
    spark: SparkSession,
    input_df: Optional[DataFrame] = None,
    curation_id: Optional[int] = None,
    tour_id_col: str = SAMPLE_TOUR_ID_COL,
    reference_timestamp_col: str = SAMPLE_LABEL_TIMESTAMP_COL,
    cache_path: Optional[str] = None,
    extra_language_ids: tuple[int, ...] | None = (29,),
    validate_duplicates: bool = True,
) -> list[dict]:
    """
    Load tour data from Spark and convert to list of dictionaries.
    
    This is the main entry point function, adapted from trainer.py.
    
    Args:
        spark: SparkSession
        input_df: Optional input DataFrame with tour_ids. If None, will fetch from samples table.
        curation_id: Optional curation ID to filter samples
        tour_id_col: Column name for tour ID
        reference_timestamp_col: Column name for reference timestamp
        cache_path: Optional path to cache JSON file
        extra_language_ids: Extra language IDs to include (default: English=29)
        validate_duplicates: Whether to validate for duplicates
        
    Returns:
        List of dictionaries, each representing a Tour object
    """
    # If cache exists, load from cache
    if cache_path and os.path.exists(cache_path):
        logger.info(f"Found cached data {cache_path}.")
        with open(cache_path, "r") as file:
            return json.load(file)
    
    # Configure Spark
    spark.conf.set("spark.sql.shuffle.partitions", "auto")
    
    # Get input DataFrame
    if input_df is None:
        if curation_id is None:
            raise ValueError("Either input_df or curation_id must be provided")
        # Fetch samples from table
        train_data = get_curation_samples(spark).filter(
            f.col(CURATION_ID_COL) == curation_id
        )
    else:
        train_data = input_df
    
    # Ensure required columns exist
    if tour_id_col not in train_data.columns:
        raise ValueError(f"Column {tour_id_col} not found in input DataFrame")
    if reference_timestamp_col not in train_data.columns:
        # Add a default timestamp column if missing
        from pyspark.sql.functions import current_timestamp
        train_data = train_data.withColumn(
            reference_timestamp_col, current_timestamp()
        )
    
    # Fetch tour object data
    logger.info("Fetching tour object data from Spark...")
    train_data = fetch_tour_object_data(
        spark,
        train_data,
        tour_id_col=tour_id_col,
        reference_timestamp_col=reference_timestamp_col,
        extra_language_ids=extra_language_ids,
        validate_duplicates=validate_duplicates,
    )
    
    # Convert to JSON
    if cache_path:
        return cache_spark_df_as_json(train_data, cache_path)
    else:
        # Return without caching
        return [r.asDict() for r in train_data.collect()]
