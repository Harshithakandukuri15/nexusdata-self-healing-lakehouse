import json
from pathlib import Path
from collections import Counter
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip


BRONZE = Path("data/lakehouse/bronze/transactions")
OUTPUT = Path("outputs/phase06_bronze_events.jsonl")
SOURCE = Path("data/raw/fault_injected_events.jsonl")


def canonical(event):
    return json.dumps(
        event,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )


def main():
    builder = (
        SparkSession.builder
        .appName("NexusData-Quality-Extraction")
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
    )

    spark = configure_spark_with_delta_pip(
        builder
    ).getOrCreate()

    try:
        bronze = spark.read.format("delta").load(
            BRONZE.resolve().as_uri()
        )

        required = {
            "raw_payload",
            "kafka_partition",
            "kafka_offset"
        }

        if not required.issubset(bronze.columns):
            raise RuntimeError(
                f"Bronze columns missing: "
                f"{required - set(bronze.columns)}"
            )

        rows = bronze.select(
            "raw_payload",
            "kafka_partition",
            "kafka_offset"
        ).orderBy(
            "kafka_partition",
            "kafka_offset"
        ).collect()

        records = [
            json.loads(row.raw_payload)
            for row in rows
        ]

        source = [
            json.loads(line)
            for line in SOURCE.read_text(
                encoding="utf-8-sig"
            ).splitlines()
            if line.strip()
        ]

        if Counter(map(canonical, records)) != Counter(
            map(canonical, source)
        ):
            raise RuntimeError(
                "Bronze payload reconciliation failed."
            )

        coordinates = [
            (row.kafka_partition, row.kafka_offset)
            for row in rows
        ]

        if len(set(coordinates)) != len(coordinates):
            raise RuntimeError(
                "Repeated Kafka coordinates in Bronze."
            )

        with OUTPUT.open("w", encoding="utf-8") as file:
            for row, event in zip(rows, records):
                file.write(json.dumps({
                    "event": event,
                    "kafka_partition": row.kafka_partition,
                    "kafka_offset": row.kafka_offset
                }, ensure_ascii=False) + "\n")

        print("Spark version:", spark.version)
        print("Bronze records extracted:", len(records))
        print("Payload reconciliation: PASS")
        print("Output:", OUTPUT)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
