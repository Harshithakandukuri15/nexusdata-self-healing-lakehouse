import json
import hashlib
import argparse
import time

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from pyspark.sql import SparkSession


SOURCE = Path("data/raw/fault_injected_events.jsonl")

STREAMING_OUTPUT = Path(
    "data/bronze/streaming_transactions"
)

REPORT_DIRECTORY = Path("outputs")

EXPECTED_PARTITIONS = {
    0: 3488,
    1: 3653,
    2: 3459
}

EXPECTED_TOPIC = "nexusdata.transactions.streaming"


def canonical_hash(event):

    payload = json.dumps(
        event,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--stage",
        choices=["before_restart", "after_restart"],
        required=True
    )

    args = parser.parse_args()

    spark = (

        SparkSession.builder

        .appName("NexusData-Streaming-Verification")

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
        print("NEXUSDATA - STREAMING INTEGRITY VERIFICATION")
        print("=" * 60)

        with SOURCE.open("r", encoding="utf-8") as file:

            source_events = [
                json.loads(line)
                for line in file
                if line.strip()
            ]

        df = spark.read.parquet(
            STREAMING_OUTPUT.resolve().as_uri()
        )

        rows = df.select(

            "raw_payload",
            "kafka_key",
            "kafka_topic",
            "kafka_partition",
            "kafka_offset"

        ).collect()

        persisted_events = [
            json.loads(row["raw_payload"])
            for row in rows
        ]

        source_hashes = Counter(
            canonical_hash(event)
            for event in source_events
        )

        persisted_hashes = Counter(
            canonical_hash(event)
            for event in persisted_events
        )

        missing_payloads = sum(
            (source_hashes - persisted_hashes).values()
        )

        unexpected_payloads = sum(
            (persisted_hashes - source_hashes).values()
        )

        matched_payloads = sum(
            (source_hashes & persisted_hashes).values()
        )

        event_ids = Counter(
            event["event_id"]
            for event in persisted_events
        )

        offsets = Counter(

            (
                row["kafka_partition"],
                row["kafka_offset"]
            )

            for row in rows

        )

        expected_offsets = {

            (partition, offset)

            for partition, count
            in EXPECTED_PARTITIONS.items()

            for offset in range(count)

        }

        actual_offsets = set(offsets)

        repeated_offsets = sum(
            count - 1
            for count in offsets.values()
        )

        missing_offsets = len(
            expected_offsets - actual_offsets
        )

        unexpected_offsets = len(
            actual_offsets - expected_offsets
        )

        partitions = Counter(
            row["kafka_partition"]
            for row in rows
        )

        duplicate_events = (
            len(persisted_events) - len(event_ids)
        )

        correct_topics = all(
            row["kafka_topic"] == EXPECTED_TOPIC
            for row in rows
        )

        correct_keys = all(
            row["kafka_key"] == event["event_id"]
            for row, event in zip(rows, persisted_events)
        )

        checks = {

            "source_count_correct":
                len(source_events) == 10600,

            "persisted_count_correct":
                len(persisted_events) == 10600,

            "payload_integrity":
                source_hashes == persisted_hashes,

            "unique_event_ids_correct":
                len(event_ids) == 10500,

            "intentional_duplicates_preserved":
                duplicate_events == 100,

            "no_repeated_offsets":
                repeated_offsets == 0,

            "no_missing_offsets":
                missing_offsets == 0,

            "no_unexpected_offsets":
                unexpected_offsets == 0,

            "partition_distribution_correct":
                dict(partitions) == EXPECTED_PARTITIONS,

            "correct_kafka_topic":
                correct_topics,

            "correct_kafka_keys":
                correct_keys

        }

        report = {

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "stage": args.stage,

            "source_events": len(source_events),

            "persisted_events": len(persisted_events),

            "matched_payloads": matched_payloads,

            "missing_payloads": missing_payloads,

            "unexpected_payloads": unexpected_payloads,

            "unique_event_ids": len(event_ids),

            "intentional_duplicate_events": duplicate_events,

            "repeated_kafka_offsets": repeated_offsets,

            "missing_kafka_offsets": missing_offsets,

            "unexpected_kafka_offsets": unexpected_offsets,

            "payload_match_percentage": round(
                matched_payloads / len(source_events) * 100,
                4
            ),

            "partition_distribution": dict(partitions),

            "checks": checks,

            "checks_passed": sum(checks.values()),

            "total_checks": len(checks),

            "execution_seconds": round(
                time.perf_counter() - started, 3
            ),

            "status": "PASS" if all(
                checks.values()
            ) else "FAIL"

        }

        REPORT_DIRECTORY.mkdir(
            parents=True, exist_ok=True
        )

        report_path = REPORT_DIRECTORY / (
            f"streaming_{args.stage}.json"
        )

        with report_path.open(
            "w", encoding="utf-8"
        ) as file:

            json.dump(report, file, indent=4)

        print("\n========== STREAMING RESULTS ==========")

        for name, value in report.items():

            if name != "checks":

                print(f"{name}: {value}")

        print("\n========== INTEGRITY CHECKS ==========")

        for name, result in checks.items():

            status = "PASS" if result else "FAIL"

            print(f"{status} | {name}")

        print("\nReport saved:", report_path)

        if report["status"] != "PASS":

            raise RuntimeError(
                "Streaming integrity verification failed"
            )

        print("\nSUCCESS: Streaming integrity verified.")

    finally:

        spark.stop()


if __name__ == "__main__":

    main()
