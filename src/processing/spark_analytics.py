import json
import time

from pathlib import Path
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from src.processing.spark_schema import RAW_EVENT_SCHEMA
from src.processing.spark_transformations import transform_transactions


INPUT = Path("data/raw/kafka_consumed_events.jsonl")

REPORT = Path("outputs/spark_business_analytics.json")


QUERIES = {

    "business_overview": """
        SELECT
            COUNT(*) AS total_events,
            COUNT(DISTINCT invoice_id) AS unique_invoices,
            COUNT(DISTINCT customer_id) AS unique_customers,
            COUNT(DISTINCT product_id) AS unique_products,
            COUNT(DISTINCT country) AS unique_countries
        FROM transactions
    """,

    "revenue_summary": """
        SELECT
            SUM(CASE
                WHEN event_type = 'SALE'
                THEN transaction_value ELSE 0
            END) AS gross_sales_value,

            SUM(CASE
                WHEN event_type IN ('RETURN', 'CANCELLATION')
                THEN transaction_value ELSE 0
            END) AS signed_adjustment_value,

            SUM(CASE
                WHEN event_type IN ('SALE', 'RETURN', 'CANCELLATION')
                THEN transaction_value ELSE 0
            END) AS net_transaction_value

        FROM transactions
    """,

    "country_performance": """
        SELECT
            country,
            COUNT(*) AS sales_lines,
            COUNT(DISTINCT invoice_id) AS sales_invoices,
            SUM(quantity_typed) AS units_sold,
            SUM(transaction_value) AS gross_sales_value
        FROM transactions
        WHERE event_type = 'SALE'
        GROUP BY country
        ORDER BY gross_sales_value DESC
        LIMIT 10
    """,

    "top_products": """
        SELECT
            product_id,
            MAX(description) AS product_description,
            SUM(quantity_typed) AS units_sold,
            SUM(transaction_value) AS gross_sales_value
        FROM transactions
        WHERE event_type = 'SALE'
        GROUP BY product_id
        ORDER BY gross_sales_value DESC
        LIMIT 10
    """,

    "customer_analytics": """
        SELECT
            customer_id,
            COUNT(DISTINCT invoice_id) AS sales_invoices,
            SUM(transaction_value) AS gross_purchase_value
        FROM transactions
        WHERE customer_id IS NOT NULL
            AND event_type = 'SALE'
        GROUP BY customer_id
        ORDER BY gross_purchase_value DESC
        LIMIT 10
    """,

    "daily_sales": """
        SELECT
            CAST(transaction_time_typed AS DATE) AS sales_date,
            COUNT(DISTINCT invoice_id) AS sales_invoices,
            SUM(quantity_typed) AS units_sold,
            SUM(transaction_value) AS gross_sales_value
        FROM transactions
        WHERE event_type = 'SALE'
        GROUP BY CAST(transaction_time_typed AS DATE)
        ORDER BY sales_date
    """,

    "event_type_analysis": """
        SELECT
            event_type,
            COUNT(*) AS event_count,
            SUM(transaction_value) AS transaction_value
        FROM transactions
        GROUP BY event_type
        ORDER BY event_count DESC
    """

}


def prepare_analytics_data(df):

    valid = df.filter(
        ~F.col("has_validation_error")
        & F.col("event_id").isNotNull()
    )

    window = Window.partitionBy("event_id").orderBy(
        F.col("kafka_partition"),
        F.col("kafka_offset")
    )

    deduplicated = (

        valid.withColumn(
            "row_number",
            F.row_number().over(window)
        )

        .filter(F.col("row_number") == 1)

        .drop("row_number")

    )

    return deduplicated


def main():

    spark = (

        SparkSession.builder

        .appName("NexusData-Spark-SQL-Analytics")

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
        print("NEXUSDATA - SPARK SQL BUSINESS ANALYTICS")
        print("=" * 60)

        raw = (

            spark.read

            .schema(RAW_EVENT_SCHEMA)

            .option("mode", "FAILFAST")

            .json(INPUT.resolve().as_uri())

        )

        transformed = transform_transactions(raw)

        transformed.cache()

        total_events = transformed.count()

        invalid_events = transformed.filter(
            F.col("has_validation_error")
            | F.col("event_id").isNull()
        ).count()

        analytics = prepare_analytics_data(transformed)

        analytics.cache()

        analytics_count = analytics.count()

        duplicates_excluded = (
            total_events
            - invalid_events
            - analytics_count
        )

        print("\n========== DATA PREPARATION ==========")

        print("Input events:", total_events)

        print("Invalid events excluded:", invalid_events)

        print("Duplicate events excluded:", duplicates_excluded)

        print("Analytics-ready events:", analytics_count)

        analytics.createOrReplaceTempView("transactions")

        results = {}

        for name, query in QUERIES.items():

            print("\n" + "=" * 60)

            print(name.upper())

            print("=" * 60)

            result = spark.sql(query)

            result.show(20, truncate=False)

            results[name] = [

                row.asDict(recursive=True)

                for row in result.collect()

            ]

        checks = {

            "input_count_correct":
                total_events == 10600,

            "invalid_events_excluded":
                invalid_events == 500,

            "duplicates_excluded":
                duplicates_excluded == 100,

            "analytics_count_correct":
                analytics_count == 10000,

            "unique_event_ids":
                analytics.select("event_id")
                .distinct().count() == analytics_count,

            "no_flagged_errors":
                analytics.filter(
                    F.col("has_validation_error")
                ).count() == 0,

            "all_sql_queries_executed":
                len(results) == len(QUERIES)

        }

        passed = all(checks.values())

        report = {

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "spark_version": spark.version,

            "currency": "GBP",

            "input_events": total_events,

            "invalid_events_excluded": invalid_events,

            "duplicates_excluded": duplicates_excluded,

            "analytics_ready_events": analytics_count,

            "sql_queries_executed": len(results),

            "business_analytics": results,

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

            json.dump(
                report,
                file,
                indent=4,
                default=str
            )

        print("\n========== ANALYTICS CHECKS ==========")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"{status} | {name}")

        print("\nReport saved:", REPORT)

        print("Execution time:", report["execution_seconds"])

        analytics.unpersist()

        transformed.unpersist()

        if not passed:

            raise RuntimeError("Analytics checks failed")

        print("\nSUCCESS: Spark SQL business analytics completed.")

    finally:

        spark.stop()


if __name__ == "__main__":

    main()
