import argparse
import json
import time
import os

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from confluent_kafka import Consumer, KafkaError


CONFIG = Path("config/kafka_config.json")
OUTPUT = Path("data/raw/kafka_consumed_events.jsonl")
REPORT = Path("outputs/kafka_consumer_report.json")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit", type=int, default=100
    )

    parser.add_argument(
        "--group",
        default="nexusdata-consumer-test-v1"
    )

    parser.add_argument(
        "--idle-timeout", type=int, default=30
    )

    args = parser.parse_args()

    if args.limit <= 0 or args.idle_timeout <= 0:
        raise ValueError("Invalid consumer arguments")

    with CONFIG.open(encoding="utf-8") as file:
        config = json.load(file)

    consumer_config = {
        "bootstrap.servers": config["bootstrap_servers"],
        **config["consumer"],
        "group.id": args.group,
        "enable.auto.commit": False,
        "enable.auto.offset.store": False
    }

    consumer = Consumer(consumer_config)

    topic = config["transaction_topic"]

    received = 0
    duplicates = 0

    seen_ids = set()
    partition_counts = Counter()
    event_types = Counter()

    print("=" * 60)
    print("NEXUSDATA - KAFKA TRANSACTION CONSUMER")
    print("=" * 60)

    print("Topic:", topic)
    print("Consumer group:", args.group)
    print("Expected events:", args.limit)

    started = time.perf_counter()
    last_message = time.monotonic()

    OUTPUT.parent.mkdir(
        parents=True, exist_ok=True
    )

    consumer.subscribe([topic])

    try:

        with OUTPUT.open(
            "a", encoding="utf-8"
        ) as file:

            while received < args.limit:

                message = consumer.poll(1.0)

                if message is None:

                    if (
                        time.monotonic() - last_message
                        >= args.idle_timeout
                    ):
                        print("Idle timeout reached.")
                        break

                    continue

                if message.error():

                    if (
                        message.error().code()
                        == KafkaError._PARTITION_EOF
                    ):
                        continue

                    raise RuntimeError(
                        str(message.error())
                    )

                last_message = time.monotonic()

                event = json.loads(
                    message.value().decode("utf-8")
                )

                event_id = event.get("event_id")

                if event_id in seen_ids:
                    duplicates += 1

                seen_ids.add(event_id)

                record = {
                    "event": event,
                    "kafka_metadata": {
                        "topic": message.topic(),
                        "partition": message.partition(),
                        "offset": message.offset(),
                        "consumed_at": datetime.now(
                            timezone.utc
                        ).isoformat()
                    }
                }

                file.write(
                    json.dumps(
                        record,
                        ensure_ascii=False
                    ) + "\n"
                )

                file.flush()
                os.fsync(file.fileno())

                consumer.commit(
                    message=message,
                    asynchronous=False
                )

                received += 1

                partition_counts[
                    message.partition()
                ] += 1

                event_types[
                    event.get("event_type", "UNKNOWN")
                ] += 1

                if received % 100 == 0:

                    print("Received:", received)

    finally:

        consumer.close()

    elapsed = time.perf_counter() - started

    report = {
        "topic": topic,
        "consumer_group": args.group,
        "expected_events": args.limit,
        "received_events": received,
        "unique_event_ids": len(seen_ids),
        "duplicate_events": duplicates,
        "execution_seconds": round(elapsed, 3),
        "throughput_events_per_second": round(
            received / elapsed, 2
        ),
        "partition_distribution": dict(
            sorted(partition_counts.items())
        ),
        "event_types": dict(event_types)
    }

    REPORT.parent.mkdir(
        parents=True, exist_ok=True
    )

    with REPORT.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== CONSUMER RESULTS ==========")

    for name, value in report.items():
        print(f"{name}: {value}")

    print("\nOutput:", OUTPUT)
    print("Report:", REPORT)

    if received != args.limit:

        raise RuntimeError(
            "Expected event count was not received"
        )

    print("\nSUCCESS: All requested events consumed.")


if __name__ == "__main__":
    main()
