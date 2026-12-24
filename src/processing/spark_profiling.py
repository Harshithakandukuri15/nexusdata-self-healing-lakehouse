import json
import time

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.processing.spark_schema import (
    RAW_EVENT_SCHEMA,
    TRANSACTION_SCHEMA
)

from src.processing.spark_transformations import (
    transform_transactions
)


INPUT = Path("data/raw/kafka_consumed_events.jsonl")

REPORT = Path("outputs/spark_profiling_report.json")


def profile_transactions(df):

    total = df.count()

    if total == 0:
        raise ValueError("Dataset is empty")

    fields = TRANSACTION_SCHEMA.fieldNames()

    missing_counts = df.agg(
        *[
            F.sum(
                F.when(
                    F.col(name).isNull()
                    | (F.trim(F.col(name).cast("string")) == ""),
                    1
                ).otherwise(0)
            ).alias(name)

            for name in fields
        ]
    ).first().asDict()

    completeness = {}

    for name, count in missing_counts.items():

        completeness[name] = {

            "missing_count": count,

            "missing_percentage": round(
                count / total * 100, 4
            ),

            "completeness_percentage": round(
                (total - count) / total * 100, 4
            )
        }

    flags = [
        "missing_invoice_id",
        "invalid_quantity",
        "invalid_price",
        "invalid_timestamp",
        "invalid_schema_version",
        "has_validation_error"
    ]

    quality = df.agg(

        F.countDistinct("event_id")
        .alias("unique_event_ids"),

        *[
            F.sum(
                F.col(flag).cast("int")
            ).alias(flag)

            for flag in flags
        ]

    ).first().asDict()

    quality["duplicate_events"] = (
        total - quality["unique_event_ids"]
    )

    quality["field_validation_pass_rate"] = round(
        (total - quality["has_validation_error"])
        / total * 100, 4
    )

    quality["event_id_uniqueness_rate"] = round(
        quality["unique_event_ids"]
        / total * 100, 4
    )

    valid_df = df.filter(
        ~F.col("has_validation_error")
    )

    numeric_statistics = {}

    for name in [
        "quantity_typed",
        "unit_price_typed",
        "transaction_value"
    ]:

        statistics = valid_df.agg(

            F.min(name).alias("minimum"),

            F.max(name).alias("maximum"),

            F.avg(name).alias("average"),

            F.stddev(name).alias("standard_deviation")

        ).first().asDict()

        numeric_statistics[name] = {

            key: str(value) if value is not None else None

            for key, value in statistics.items()
        }

    countries = (

        df.groupBy("country")

        .count()

        .orderBy(F.desc("count"))

        .limit(10)

        .collect()

    )

    country_distribution = [

        row.asDict() for row in countries

    ]

    date_range = valid_df.agg(

        F.min("transaction_time_typed")
        .alias("earliest_transaction"),

        F.max("transaction_time_typed")
        .alias("latest_transaction")

    ).first().asDict()

    date_range = {

        key: str(value) if value is not None else None

        for key, value in date_range.items()
    }

    return {

        "total_events": total,

        "field_completeness": completeness,

        "data_quality": quality,

        "numeric_statistics": numeric_statistics,

        "top_countries": country_distribution,

        "transaction_date_range": date_range

    }


def main():

    spark = (

        SparkSession.builder

        .appName("NexusData-Distributed-Profiling")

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
        print("NEXUSDATA - DISTRIBUTED DATA PROFILING")
        print("=" * 60)

        raw_df = (

            spark.read

            .schema(RAW_EVENT_SCHEMA)

            .option("mode", "FAILFAST")

            .json(INPUT.resolve().as_uri())

        )

        df = transform_transactions(raw_df)

        df.cache()

        profile = profile_transactions(df)

        print("\n========== DATASET OVERVIEW ==========")

        print("Total events:", profile["total_events"])

        print("\n========== FIELD COMPLETENESS ==========")

        for name, values in profile["field_completeness"].items():

            print(
                f"{name}: "
                f"missing={values['missing_count']}, "
                f"completeness={values['completeness_percentage']}%"
            )

        print("\n========== DATA QUALITY ==========")

        for name, value in profile["data_quality"].items():

            print(f"{name}: {value}")

        print("\n========== NUMERICAL STATISTICS ==========")

        for name, statistics in profile["numeric_statistics"].items():

            print(f"\n{name}")

            for key, value in statistics.items():

                print(f"  {key}: {value}")

        print("\n========== TOP COUNTRIES ==========")

        for row in profile["top_countries"]:

            print(f"{row['country']}: {row['count']}")

        print("\n========== TRANSACTION DATE RANGE ==========")

        for key, value in profile["transaction_date_range"].items():

            print(f"{key}: {value}")

        quality = profile["data_quality"]

        checks = {

            "total_events_correct":
                profile["total_events"] == 10600,

            "unique_event_ids_correct":
                quality["unique_event_ids"] == 10500,

            "duplicate_count_correct":
                quality["duplicate_events"] == 100,

            "missing_invoice_count_correct":
                quality["missing_invoice_id"] == 100,

            "invalid_quantity_count_correct":
                quality["invalid_quantity"] == 100,

            "invalid_price_count_correct":
                quality["invalid_price"] == 100,

            "invalid_timestamp_count_correct":
                quality["invalid_timestamp"] == 100,

            "schema_mismatch_count_correct":
                quality["invalid_schema_version"] == 100,

            "validation_error_count_correct":
                quality["has_validation_error"] == 500

        }

        passed = all(checks.values())

        report = {

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "spark_version": spark.version,

            "execution_mode": spark.sparkContext.master,

            **profile,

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

        print("\n========== PROFILING CHECKS ==========")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"{status} | {name}")

        print("\nReport saved:", REPORT)

        print("Execution time:", report["execution_seconds"])

        df.unpersist()

        if not passed:

            raise RuntimeError("Profiling checks failed")

        print("\nSUCCESS: Distributed data profiling completed.")

    finally:

        spark.stop()


if __name__ == "__main__":

    main()
