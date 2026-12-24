import json
import time
import statistics

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.processing.spark_schema import RAW_EVENT_SCHEMA
from src.processing.spark_transformations import transform_transactions
from src.processing.spark_analytics import prepare_analytics_data


INPUT = Path("data/raw/kafka_consumed_events.jsonl")

REPORT = Path("outputs/spark_benchmark_report.json")

REPETITIONS = 3

CONFIGURATIONS = [

    {"name": "A_baseline", "threads": 1, "partitions": 2},

    {"name": "B_parallel", "threads": 2, "partitions": 2},

    {"name": "C_optimized", "threads": 2, "partitions": 4},

    {"name": "D_high_partitions", "threads": 2, "partitions": 8}

]


def execute_workload(spark):

    raw = (
        spark.read
        .schema(RAW_EVENT_SCHEMA)
        .option("mode", "FAILFAST")
        .json(INPUT.resolve().as_uri())
    )

    transformed = transform_transactions(raw)

    analytics = prepare_analytics_data(transformed)

    result = (

        analytics.groupBy("country")

        .agg(

            F.count("*").alias("events"),

            F.sum("transaction_value")
            .alias("transaction_value")

        )

        .orderBy("country")

        .collect()

    )

    return [
        row.asDict(recursive=True)
        for row in result
    ]


def benchmark(configuration):

    spark = (

        SparkSession.builder

        .appName(
            "NexusData-" + configuration["name"]
        )

        .master(
            f"local[{configuration['threads']}]"
        )

        .config("spark.driver.memory", "1g")

        .config(
            "spark.sql.shuffle.partitions",
            str(configuration["partitions"])
        )

        .config(
            "spark.sql.adaptive.enabled", "false"
        )

        .config("spark.sql.session.timeZone", "UTC")

        .config("spark.ui.enabled", "false")

        .getOrCreate()

    )

    try:

        spark.sparkContext.setLogLevel("ERROR")

        print("\n" + "=" * 60)

        print(configuration["name"])

        print("=" * 60)

        print("Threads:", configuration["threads"])

        print("Shuffle partitions:", configuration["partitions"])

        print("Warming up Spark...")

        reference = execute_workload(spark)

        durations = []

        for run in range(REPETITIONS):

            spark.catalog.clearCache()

            started = time.perf_counter()

            result = execute_workload(spark)

            elapsed = time.perf_counter() - started

            if result != reference:

                raise RuntimeError(
                    "Inconsistent benchmark results"
                )

            durations.append(elapsed)

            print(
                f"Run {run + 1}: "
                f"{elapsed:.3f} seconds"
            )

        median_time = statistics.median(durations)

        processed_events = sum(
            row["events"] for row in reference
        )

        return {

            **configuration,

            "repetitions": REPETITIONS,

            "execution_times_seconds": [
                round(value, 3)
                for value in durations
            ],

            "median_seconds": round(median_time, 3),

            "minimum_seconds": round(min(durations), 3),

            "maximum_seconds": round(max(durations), 3),

            "analytics_events": processed_events,

            "throughput_events_per_second": round(
                processed_events / median_time, 2
            ),

            "result": reference

        }

    finally:

        spark.stop()


def main():

    print("=" * 60)
    print("NEXUSDATA - SPARK PERFORMANCE BENCHMARK")
    print("=" * 60)

    started = time.perf_counter()

    results = []

    for configuration in CONFIGURATIONS:

        results.append(
            benchmark(configuration)
        )

    baseline = results[0]["median_seconds"]

    reference = results[0]["result"]

    consistent = all(
        item["result"] == reference
        for item in results
    )

    for item in results:

        item["speedup_vs_baseline"] = round(
            baseline / item["median_seconds"], 3
        )

        item["time_reduction_percentage"] = round(
            (baseline - item["median_seconds"])
            / baseline * 100, 2
        )

        del item["result"]

    fastest = min(
        results,
        key=lambda item: item["median_seconds"]
    )

    checks = {

        "all_configurations_tested":
            len(results) == 4,

        "all_repetitions_completed":
            all(
                len(item["execution_times_seconds"]) == 3
                for item in results
            ),

        "analytics_count_correct":
            all(
                item["analytics_events"] == 10000
                for item in results
            ),

        "results_consistent":
            consistent

    }

    passed = all(checks.values())

    report = {

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "benchmark_configurations": results,

        "fastest_configuration": fastest,

        "checks": checks,

        "checks_passed": sum(checks.values()),

        "total_checks": len(checks),

        "total_benchmark_seconds": round(
            time.perf_counter() - started, 3
        ),

        "status": "PASS" if passed else "FAIL"

    }

    REPORT.parent.mkdir(
        parents=True, exist_ok=True
    )

    with REPORT.open("w", encoding="utf-8") as file:

        json.dump(report, file, indent=4)

    print("\n========== BENCHMARK RESULTS ==========")

    for item in results:

        print(
            f"{item['name']} | "
            f"{item['median_seconds']} sec | "
            f"{item['throughput_events_per_second']} events/sec | "
            f"Speedup: {item['speedup_vs_baseline']}x"
        )

    print("\nFastest configuration:", fastest["name"])

    print("Median execution time:", fastest["median_seconds"])

    print("Speedup:", fastest["speedup_vs_baseline"])

    print("\n========== VALIDATION CHECKS ==========")

    for name, result in checks.items():

        status = "PASS" if result else "FAIL"

        print(f"{status} | {name}")

    print("\nReport saved:", REPORT)

    if not passed:

        raise RuntimeError("Benchmark validation failed")

    print("\nSUCCESS: Spark performance benchmarking completed.")


if __name__ == "__main__":

    main()
