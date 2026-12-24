import json
import time

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


INPUT = Path("data/raw/kafka_consumed_events.jsonl")

REPORT = Path("outputs/spark_ingestion_report.json")


def main():

    spark = (
        SparkSession.builder
        .appName("NexusData-Transaction-Ingestion")
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )

    try:

        spark.sparkContext.setLogLevel("ERROR")

        started = time.perf_counter()

        print("=" * 60)
        print("NEXUSDATA - PYSPARK DATA INGESTION")
        print("=" * 60)

        print("Spark version:", spark.version)
        print("Execution mode:", spark.sparkContext.master)

        raw_df = (
            spark.read
            .option("mode", "FAILFAST")
            .json(INPUT.resolve().as_uri())
        )

        print("\n========== ORIGINAL SCHEMA ==========")

        raw_df.printSchema()

        print("\n========== FLATTENING DATA ==========")

        transactions = raw_df.select(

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

        transactions.cache()

        print("\n========== FLATTENED SCHEMA ==========")

        transactions.printSchema()

        print("\n========== SAMPLE TRANSACTIONS ==========")

        transactions.select(

            "invoice_id",
            "product_id",
            "quantity",
            "unit_price",
            "country",
            "event_type",
            "kafka_partition"

        ).show(10, truncate=False)

        print("\n========== DATASET STATISTICS ==========")

        statistics = transactions.agg(

            F.count("*")
            .alias("total_events"),

            F.countDistinct("event_id")
            .alias("unique_event_ids"),

            F.countDistinct("country")
            .alias("unique_countries"),

            F.countDistinct("product_id")
            .alias("unique_products"),

            F.countDistinct("invoice_id")
            .alias("unique_invoices"),

            F.sum(
                F.when(
                    F.col("invoice_id").isNull(), 1
                ).otherwise(0)
            ).alias("missing_invoice_ids")

        ).first().asDict()

        statistics["duplicate_events"] = (
            statistics["total_events"]
            - statistics["unique_event_ids"]
        )

        for name, value in statistics.items():
            print(f"{name}: {value}")

        print("\n========== KAFKA PARTITION DISTRIBUTION ==========")

        partitions = (
            transactions
            .groupBy("kafka_partition")
            .count()
            .orderBy("kafka_partition")
        )

        partitions.show()

        print("\n========== EVENT TYPE DISTRIBUTION ==========")

        event_types = (
            transactions
            .groupBy("event_type")
            .count()
            .orderBy(F.desc("count"))
        )

        event_types.show()

        partition_distribution = {
            str(row["kafka_partition"]): row["count"]
            for row in partitions.collect()
        }

        event_distribution = {
            row["event_type"]: row["count"]
            for row in event_types.collect()
        }

        checks = {

            "total_events_correct":
                statistics["total_events"] == 10600,

            "unique_event_ids_correct":
                statistics["unique_event_ids"] == 10500,

            "duplicates_preserved":
                statistics["duplicate_events"] == 100,

            "missing_invoice_faults_preserved":
                statistics["missing_invoice_ids"] == 100,

            "partition_distribution_correct":
                partition_distribution == {
                    "0": 3488,
                    "1": 3653,
                    "2": 3459
                }
        }

        passed = all(checks.values())

        report = {

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "spark_version": spark.version,

            "execution_mode": spark.sparkContext.master,

            "dataframe_columns": len(
                transactions.columns
            ),

            "dataframe_partitions":
                transactions.rdd.getNumPartitions(),

            **statistics,

            "kafka_partition_distribution":
                partition_distribution,

            "event_type_distribution":
                event_distribution,

            "checks": checks,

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

        print("\n========== INGESTION CHECKS ==========")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"{status} | {name}")

        print("\nReport saved:", REPORT)

        print("Execution time:", report["execution_seconds"])

        transactions.unpersist()

        if not passed:
            raise RuntimeError("Spark ingestion checks failed")

        print("\nSUCCESS: All transaction events loaded into PySpark.")

    finally:

        spark.stop()


if __name__ == "__main__":
    main()
