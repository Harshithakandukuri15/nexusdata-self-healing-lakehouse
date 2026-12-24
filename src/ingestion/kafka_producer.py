import argparse
import json
import time

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from confluent_kafka import Producer


CONFIG = Path("config/kafka_config.json")
INPUT = Path("data/raw/fault_injected_events.jsonl")
REPORT = Path("outputs/kafka_producer_report.json")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit", type=int, default=10600
    )

    parser.add_argument(
        "--rate", type=float, default=0
    )

    args = parser.parse_args()

    if args.limit <= 0 or args.rate < 0:
        raise ValueError("Invalid limit or rate")

    with CONFIG.open(encoding="utf-8") as file:
        config = json.load(file)

    producer_config = {
        "bootstrap.servers": config["bootstrap_servers"],
        **config["producer"],
        "message.timeout.ms": 30000,
        "client.id": "nexusdata-producer"
    }

    producer = Producer(producer_config)

    topic = config["transaction_topic"]

    statistics = {
        "submitted": 0,
        "delivered": 0,
        "failed": 0
    }

    partition_counts = Counter()
    errors = []

    def delivery_callback(error, message):

        if error is not None:

            statistics["failed"] += 1
            errors.append(str(error))

        else:

            statistics["delivered"] += 1

            partition_counts[
                message.partition()
            ] += 1

    print("=" * 60)
    print("NEXUSDATA - KAFKA TRANSACTION PRODUCER")
    print("=" * 60)

    print("Topic:", topic)
    print("Input:", INPUT)
    print("Event limit:", args.limit)
    print("Target rate:", args.rate or "Unlimited")

    started = time.perf_counter()

    with INPUT.open(encoding="utf-8") as file:

        for line in file:

            if statistics["submitted"] >= args.limit:
                break

            if not line.strip():
                continue

            event = json.loads(line)

            key = event["event_id"].encode("utf-8")

            value = json.dumps(
                event,
                ensure_ascii=False,
                allow_nan=False
            ).encode("utf-8")

            deadline = time.monotonic() + 30

            while True:

                try:

                    producer.produce(
                        topic=topic,
                        key=key,
                        value=value,
                        on_delivery=delivery_callback
                    )

                    break

                except BufferError:

                    if time.monotonic() >= deadline:
                        raise TimeoutError(
                            "Producer queue remained full"
                        )

                    producer.poll(0.5)

            statistics["submitted"] += 1

            producer.poll(0)

            if statistics["submitted"] % 1000 == 0:

                print(
                    "Submitted:",
                    statistics["submitted"],
                    "| Acknowledged:",
                    statistics["delivered"]
                )

            if args.rate > 0:

                target = (
                    started
                    + statistics["submitted"] / args.rate
                )

                delay = target - time.perf_counter()

                if delay > 0:
                    time.sleep(delay)

    pending = producer.flush(60)

    elapsed = time.perf_counter() - started

    submitted = statistics["submitted"]
    delivered = statistics["delivered"]

    report = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "topic": topic,

        "submitted_events": submitted,

        "delivered_events": delivered,

        "failed_events": statistics["failed"],

        "pending_events": pending,

        "delivery_success_percentage": round(
            delivered / submitted * 100, 2
        ) if submitted else 0,

        "execution_seconds": round(elapsed, 3),

        "throughput_events_per_second": round(
            delivered / elapsed, 2
        ),

        "partition_distribution": dict(
            sorted(partition_counts.items())
        ),

        "errors": errors
    }

    REPORT.parent.mkdir(
        parents=True, exist_ok=True
    )

    with REPORT.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== PRODUCER RESULTS ==========")

    for name, value in report.items():
        print(f"{name}: {value}")

    print("\nReport saved:", REPORT)

    if (
        submitted != args.limit
        or statistics["failed"] > 0
        or pending > 0
        or delivered != submitted
    ):
        raise RuntimeError(
            "Requested event delivery was incomplete"
        )

    print("\nSUCCESS: All requested events delivered.")


if __name__ == "__main__":
    main()
