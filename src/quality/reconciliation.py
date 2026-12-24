import json
import hashlib
import time

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone


SOURCE = Path("data/raw/fault_injected_events.jsonl")
CONSUMED = Path("data/raw/kafka_consumed_events.jsonl")
REPORT = Path("outputs/kafka_reconciliation_report.json")

EXPECTED_EVENTS = 10600
EXPECTED_UNIQUE_IDS = 10500
EXPECTED_DUPLICATES = 100

EXPECTED_TOPIC = "nexusdata.transactions.benchmark"

EXPECTED_PARTITIONS = {
    0: 3488,
    1: 3653,
    2: 3459
}


def event_hash(event):

    canonical = json.dumps(
        event,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def read_jsonl(path):

    with path.open(encoding="utf-8") as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def main():

    started = time.perf_counter()

    print("=" * 60)
    print("NEXUSDATA - DATA RECONCILIATION ENGINE")
    print("=" * 60)

    source_events = read_jsonl(SOURCE)

    consumed_records = read_jsonl(CONSUMED)

    consumed_events = [
        record["event"]
        for record in consumed_records
    ]

    source_hashes = Counter(
        event_hash(event)
        for event in source_events
    )

    consumed_hashes = Counter(
        event_hash(event)
        for event in consumed_events
    )

    source_ids = Counter(
        event["event_id"]
        for event in source_events
    )

    consumed_ids = Counter(
        event["event_id"]
        for event in consumed_events
    )

    missing_payloads = sum(
        (source_hashes - consumed_hashes).values()
    )

    unexpected_payloads = sum(
        (consumed_hashes - source_hashes).values()
    )

    matched_payloads = sum(
        (source_hashes & consumed_hashes).values()
    )

    source_duplicates = sum(
        count - 1
        for count in source_ids.values()
    )

    consumed_duplicates = sum(
        count - 1
        for count in consumed_ids.values()
    )

    partition_counts = Counter()
    offset_counts = Counter()
    topics = set()

    for record in consumed_records:

        metadata = record["kafka_metadata"]

        topic = metadata["topic"]
        partition = metadata["partition"]
        offset = metadata["offset"]

        topics.add(topic)

        partition_counts[partition] += 1

        offset_counts[
            (topic, partition, offset)
        ] += 1

    repeated_offsets = sum(
        count - 1
        for count in offset_counts.values()
    )

    expected_offsets = {
        (EXPECTED_TOPIC, partition, offset)
        for partition, count in EXPECTED_PARTITIONS.items()
        for offset in range(count)
    }

    actual_offsets = set(offset_counts)

    missing_offsets = len(
        expected_offsets - actual_offsets
    )

    unexpected_offsets = len(
        actual_offsets - expected_offsets
    )

    checks = {

        "source_count_correct":
            len(source_events) == EXPECTED_EVENTS,

        "consumed_count_correct":
            len(consumed_events) == EXPECTED_EVENTS,

        "payload_integrity":
            source_hashes == consumed_hashes,

        "event_id_frequency_match":
            source_ids == consumed_ids,

        "unique_event_ids_correct":
            len(consumed_ids) == EXPECTED_UNIQUE_IDS,

        "intentional_duplicates_preserved":
            source_duplicates == EXPECTED_DUPLICATES
            and consumed_duplicates == EXPECTED_DUPLICATES,

        "partition_distribution_correct":
            dict(partition_counts) == EXPECTED_PARTITIONS,

        "no_repeated_kafka_offsets":
            repeated_offsets == 0,

        "complete_kafka_offsets":
            missing_offsets == 0
            and unexpected_offsets == 0,

        "correct_kafka_topic":
            topics == {EXPECTED_TOPIC}
    }

    passed = all(checks.values())

    report = {

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "source_events": len(source_events),

        "consumed_events": len(consumed_events),

        "matched_payloads": matched_payloads,

        "missing_payloads": missing_payloads,

        "unexpected_payloads": unexpected_payloads,

        "source_unique_event_ids": len(source_ids),

        "consumed_unique_event_ids": len(consumed_ids),

        "source_duplicate_events": source_duplicates,

        "consumed_duplicate_events": consumed_duplicates,

        "repeated_kafka_offsets": repeated_offsets,

        "missing_kafka_offsets": missing_offsets,

        "unexpected_kafka_offsets": unexpected_offsets,

        "payload_match_percentage": round(
            matched_payloads / len(source_events) * 100,
            4
        ) if source_events else 0,

        "partition_distribution": dict(
            sorted(partition_counts.items())
        ),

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

    print("\n========== RECONCILIATION RESULTS ==========")

    for name, value in report.items():

        if name != "checks":
            print(f"{name}: {value}")

    print("\n========== INTEGRITY CHECKS ==========")

    for name, result in checks.items():

        status = "PASS" if result else "FAIL"

        print(f"{status} | {name}")

    print("\nReport saved:", REPORT)

    if not passed:

        raise RuntimeError(
            "Data reconciliation failed"
        )

    print("\nSUCCESS: End-to-end data integrity verified.")


if __name__ == "__main__":
    main()
