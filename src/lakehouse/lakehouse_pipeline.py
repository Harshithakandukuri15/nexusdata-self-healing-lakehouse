import json
import time
from datetime import datetime, timezone
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from src.lakehouse.delta_session import create_delta_session
from src.processing.spark_schema import TRANSACTION_SCHEMA
from src.processing.spark_transformations import transform_transactions
from src.processing.spark_analytics import QUERIES


ROOT = Path("data/lakehouse")
SOURCE = Path("data/bronze/streaming_transactions")

BRONZE = ROOT / "bronze/transactions"
SILVER = ROOT / "silver/transactions"
QUARANTINE = ROOT / "quarantine/transactions"
GOLD = ROOT / "gold"

REPORT = Path("outputs/delta_lakehouse_report.json")


def uri(path):
    return path.resolve().as_uri()


def write_delta(df, path):
    (
        df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(uri(path))
    )


def read_delta(spark, path):
    return spark.read.format("delta").load(uri(path))


def build_bronze(spark):
    print("\n========== BRONZE LAYER ==========")

    raw = spark.read.parquet(uri(SOURCE))

    bronze = raw.withColumn(
        "bronze_ingested_at",
        F.current_timestamp()
    )

    write_delta(bronze, BRONZE)

    result = read_delta(spark, BRONZE)

    count = result.count()

    print("Bronze records:", count)

    if count != 10600:
        raise RuntimeError("Unexpected Bronze count")

    return result


def build_silver_and_quarantine(spark, bronze):
    print("\n========== SILVER AND QUARANTINE ==========")

    nested = bronze.select(
        F.from_json(
            F.col("raw_payload"),
            TRANSACTION_SCHEMA
        ).alias("event"),

        F.struct(
            F.col("kafka_topic").alias("topic"),
            F.col("kafka_partition").cast("long").alias("partition"),
            F.col("kafka_offset").alias("offset"),
            F.col("spark_processed_at").cast("string").alias("consumed_at")
        ).alias("kafka_metadata"),

        "raw_payload",
        "bronze_ingested_at"
    )

    transformed = transform_transactions(nested)

    # Restore raw payload and lineage using unique Kafka coordinates.
    lineage = bronze.select(
        "kafka_topic",
        "kafka_partition",
        "kafka_offset",
        "raw_payload",
        "bronze_ingested_at",
        "kafka_timestamp",
        "spark_processed_at"
    )

    transformed = transformed.join(
        lineage,
        ["kafka_topic", "kafka_partition", "kafka_offset"],
        "inner"
    )

    invalid_condition = (
        F.coalesce(F.col("has_validation_error"), F.lit(True))
        | F.col("event_id").isNull()
        | (F.trim(F.col("event_id")) == "")
    )

    invalid = (
        transformed
        .filter(invalid_condition)
        .withColumn(
            "quarantine_reason",
            F.lit("VALIDATION_ERROR")
        )
    )

    valid = transformed.filter(~invalid_condition)

    window = (
        Window.partitionBy("event_id")
        .orderBy(
            "kafka_topic",
            "kafka_partition",
            "kafka_offset"
        )
    )

    ranked = valid.withColumn(
        "_record_rank",
        F.row_number().over(window)
    )

    silver = (
        ranked
        .filter(F.col("_record_rank") == 1)
        .drop("_record_rank")
        .withColumn("silver_processed_at", F.current_timestamp())
    )

    duplicates = (
        ranked
        .filter(F.col("_record_rank") > 1)
        .drop("_record_rank")
        .withColumn(
            "quarantine_reason",
            F.lit("DUPLICATE_EVENT")
        )
    )

    quarantine = (
        invalid.unionByName(duplicates)
        .withColumn("quarantined_at", F.current_timestamp())
    )

    write_delta(silver, SILVER)
    write_delta(quarantine, QUARANTINE)

    silver_result = read_delta(spark, SILVER)
    quarantine_result = read_delta(spark, QUARANTINE)

    print("Silver records:", silver_result.count())
    print("Quarantine records:", quarantine_result.count())

    quarantine_result.groupBy(
        "quarantine_reason"
    ).count().show(truncate=False)

    return silver_result, quarantine_result


def build_gold(spark, silver):
    print("\n========== GOLD LAYER ==========")

    silver.createOrReplaceTempView("transactions")

    results = {}

    for name, query in QUERIES.items():
        print("\nCreating Gold table:", name)

        result = spark.sql(query)

        destination = GOLD / name

        write_delta(result, destination)

        saved = read_delta(spark, destination)

        results[name] = {
            "rows": saved.count(),
            "path": str(destination),
            "columns": saved.columns
        }

        saved.show(5, truncate=False)

    return results


def verify_merge(spark):
    print("\n========== IDEMPOTENT MERGE ==========")

    table = DeltaTable.forPath(spark, uri(SILVER))

    before = table.toDF().count()

    replay = table.toDF().limit(100)

    (
        table.alias("target")
        .merge(
            replay.alias("source"),
            "target.event_id = source.event_id"
        )
        .whenNotMatchedInsertAll()
        .execute()
    )

    after = table.toDF().count()

    print("Before replay:", before)
    print("After replay:", after)

    return {
        "before": before,
        "after": after,
        "additional_records": after - before,
        "passed": before == after == 10000
    }


def verify_integrity(spark, gold_results, merge_result):
    print("\n========== LAKEHOUSE INTEGRITY ==========")

    bronze = read_delta(spark, BRONZE)
    silver = read_delta(spark, SILVER)
    quarantine = read_delta(spark, QUARANTINE)

    bronze_count = bronze.count()
    silver_count = silver.count()
    quarantine_count = quarantine.count()

    invalid_count = quarantine.filter(
        F.col("quarantine_reason") == "VALIDATION_ERROR"
    ).count()

    duplicate_count = quarantine.filter(
        F.col("quarantine_reason") == "DUPLICATE_EVENT"
    ).count()

    unique_silver = silver.select(
        "event_id"
    ).distinct().count()

    metadata_columns = [
        "kafka_topic",
        "kafka_partition",
        "kafka_offset",
        "raw_payload"
    ]

    routed = (
        silver.select(*metadata_columns)
        .unionByName(
            quarantine.select(*metadata_columns)
        )
    )

    bronze_payloads = bronze.select(*metadata_columns)

    missing = bronze_payloads.exceptAll(routed).count()
    unexpected = routed.exceptAll(bronze_payloads).count()

    revenue = read_delta(
        spark,
        GOLD / "revenue_summary"
    ).first().asDict()

    checks = {
        "bronze_count_correct": bronze_count == 10600,
        "silver_count_correct": silver_count == 10000,
        "quarantine_count_correct": quarantine_count == 600,
        "invalid_count_correct": invalid_count == 500,
        "duplicate_count_correct": duplicate_count == 100,
        "silver_ids_unique": unique_silver == silver_count,
        "record_conservation": (
            bronze_count == silver_count + quarantine_count
        ),
        "no_missing_payloads": missing == 0,
        "no_unexpected_payloads": unexpected == 0,
        "silver_validation_passed": silver.filter(
            F.col("has_validation_error").isNull()
            | F.col("has_validation_error")
            | F.col("event_id").isNull()
        ).count() == 0,
        "gold_tables_created": len(gold_results) == 7,
        "merge_idempotency": merge_result["passed"],
        "delta_transaction_logs_exist": all(
            (path / "_delta_log").is_dir()
            for path in [
                BRONZE,
                SILVER,
                QUARANTINE,
                *[GOLD / name for name in gold_results]
            ]
        )
    }

    return {
        "bronze_records": bronze_count,
        "silver_records": silver_count,
        "quarantine_records": quarantine_count,
        "invalid_records": invalid_count,
        "duplicate_records": duplicate_count,
        "unique_silver_ids": unique_silver,
        "missing_payloads": missing,
        "unexpected_payloads": unexpected,
        "gold_tables": gold_results,
        "revenue_summary": revenue,
        "merge_verification": merge_result,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "total_checks": len(checks),
        "status": "PASS" if all(checks.values()) else "FAIL"
    }


def main():
    start = time.perf_counter()

    spark = create_delta_session()

    try:
        bronze = build_bronze(spark)

        silver, quarantine = build_silver_and_quarantine(
            spark,
            bronze
        )

        gold_results = build_gold(spark, silver)

        merge_result = verify_merge(spark)

        report = verify_integrity(
            spark,
            gold_results,
            merge_result
        )

        report["timestamp"] = datetime.now(
            timezone.utc
        ).isoformat()

        report["spark_version"] = spark.version

        report["execution_seconds"] = round(
            time.perf_counter() - start,
            3
        )

        REPORT.write_text(
            json.dumps(report, indent=4, default=str),
            encoding="utf-8"
        )

        print(json.dumps(report, indent=4, default=str))

        if report["status"] != "PASS":
            raise RuntimeError("Lakehouse verification failed")

        print("SUCCESS: Delta Lakehouse verified.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
