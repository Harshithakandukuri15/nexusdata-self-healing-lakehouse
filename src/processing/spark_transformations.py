import json
import time

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.processing.spark_schema import RAW_EVENT_SCHEMA


INPUT = Path("data/raw/kafka_consumed_events.jsonl")

REPORT = Path("outputs/spark_transformation_report.json")


def transform_transactions(df):

    result = (

        df.select(

            "event.*",

            F.col("kafka_metadata.topic")
            .alias("kafka_topic"),

            F.col("kafka_metadata.partition")
            .alias("kafka_partition"),

            F.col("kafka_metadata.offset")
            .alias("kafka_offset"),

            F.col("kafka_metadata.consumed_at")
            .alias("consumed_at")

        )

        .withColumn(
            "quantity_typed",
            F.expr("try_cast(quantity AS INT)")
        )

        .withColumn(
            "unit_price_typed",
            F.expr(
                "try_cast(unit_price AS DECIMAL(18,4))"
            )
        )

        .withColumn(
            "transaction_time_typed",
            F.expr(
                "try_cast(transaction_time AS TIMESTAMP_NTZ)"
            )
        )

        .withColumn(
            "ingestion_time_typed",
            F.expr(
                "try_cast(ingestion_time AS TIMESTAMP)"
            )
        )

        .withColumn(
            "missing_invoice_id",
            F.col("invoice_id").isNull()
            | (F.trim(F.col("invoice_id")) == "")
        )

        .withColumn(
            "invalid_quantity",
            F.col("quantity_typed").isNull()
        )

        .withColumn(
            "invalid_price",
            F.col("unit_price_typed").isNull()
        )

        .withColumn(
            "invalid_timestamp",
            F.col("transaction_time_typed").isNull()
        )

        .withColumn(
            "invalid_schema_version",
            ~F.col("schema_version").eqNullSafe("1.0.0")
        )

        .withColumn(
            "transaction_value",
            F.col("quantity_typed")
            * F.col("unit_price_typed")
        )

        .withColumn(
            "has_validation_error",

            F.col("missing_invoice_id")
            | F.col("invalid_quantity")
            | F.col("invalid_price")
            | F.col("invalid_timestamp")
            | F.col("invalid_schema_version")
        )

    )

    return result


def main():

    spark = (

        SparkSession.builder

        .appName("NexusData-Schema-Transformation")

        .master("local[2]")

        .config("spark.driver.memory", "1g")

        .config("spark.sql.shuffle.partitions", "4")

        .config("spark.sql.session.timeZone", "UTC")

        .config("spark.ui.enabled", "false")

        .getOrCreate()

    )

    try:

        spark.sparkContext.setLogLevel("ERROR")

        started = time.perf_counter()

        print("=" * 60)
        print("NEXUSDATA - SCHEMA TRANSFORMATION ENGINE")
        print("=" * 60)

        raw_df = (

            spark.read

            .schema(RAW_EVENT_SCHEMA)

            .option("mode", "FAILFAST")

            .json(INPUT.resolve().as_uri())

        )

        transformed = transform_transactions(raw_df)

        transformed.cache()

        print("\n========== TRANSFORMED SCHEMA ==========")

        transformed.printSchema()

        print("\n========== VALIDATION STATISTICS ==========")

        flags = [

            "missing_invoice_id",

            "invalid_quantity",

            "invalid_price",

            "invalid_timestamp",

            "invalid_schema_version",

            "has_validation_error"

        ]

        metrics = transformed.agg(

            F.count("*").alias("total_events"),

            F.countDistinct("event_id")
            .alias("unique_event_ids"),

            *[
                F.sum(
                    F.col(flag).cast("int")
                ).alias(flag)
                for flag in flags
            ]

        ).first().asDict()

        metrics["duplicate_events"] = (

            metrics["total_events"]

            - metrics["unique_event_ids"]

        )

        metrics["events_without_flagged_errors"] = (

            metrics["total_events"]

            - metrics["has_validation_error"]

        )

        for name, value in metrics.items():

            print(f"{name}: {value}")

        print("\n========== SAMPLE INVALID EVENTS ==========")

        transformed.filter(

            F.col("has_validation_error")

        ).select(

            "invoice_id",

            "quantity",

            "quantity_typed",

            "unit_price",

            "unit_price_typed",

            "transaction_time",

            "schema_version"

        ).show(15, truncate=False)

        checks = {

            "all_events_preserved":
                metrics["total_events"] == 10600,

            "unique_ids_preserved":
                metrics["unique_event_ids"] == 10500,

            "missing_invoice_faults_detected":
                metrics["missing_invoice_id"] == 100,

            "invalid_quantity_faults_detected":
                metrics["invalid_quantity"] == 100,

            "invalid_price_faults_detected":
                metrics["invalid_price"] == 100,

            "invalid_timestamp_faults_detected":
                metrics["invalid_timestamp"] == 100,

            "schema_version_faults_detected":
                metrics["invalid_schema_version"] == 100,

            "validation_error_count_correct":
                metrics["has_validation_error"] == 500,

            "duplicates_preserved":
                metrics["duplicate_events"] == 100

        }

        passed = all(checks.values())

        report = {

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "spark_version": spark.version,

            **metrics,

            "checks": checks,

            "checks_passed": sum(checks.values()),

            "total_checks": len(checks),

            "execution_seconds": round(
                time.perf_counter() - started, 3
            ),

            "status": "PASS" if passed else "FAIL"

        }

        REPORT.parent.mkdir(
            parents=True, exist_ok=True
        )

        with REPORT.open("w", encoding="utf-8") as file:

            json.dump(report, file, indent=4)

        print("\n========== TRANSFORMATION CHECKS ==========")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"{status} | {name}")

        print("\nReport saved:", REPORT)

        transformed.unpersist()

        if not passed:

            raise RuntimeError(
                "Transformation checks failed"
            )

        print("\nSUCCESS: Schema transformation verified.")

    finally:

        spark.stop()


if __name__ == "__main__":

    main()
