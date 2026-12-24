import json
import statistics
import time

from datetime import datetime, timezone
from pathlib import Path

from src.monitoring.report_loader import read_transactions
from src.monitoring.business_metrics import (
    prepare_transactions,
    business_summary,
)
from src.quality.rule_engine import detect_records

ROOT = Path(__file__).resolve().parents[2]


def measure(operation, records, repetitions=5):
    operation()

    durations = []

    for _ in range(repetitions):
        start = time.perf_counter()
        operation()
        durations.append(time.perf_counter() - start)

    median = statistics.median(durations)

    return {
        "records": records,
        "repetitions": repetitions,
        "median_seconds": median,
        "minimum_seconds": min(durations),
        "maximum_seconds": max(durations),
        "records_per_second": (
            records / median if median > 0 else None
        ),
        "individual_seconds": durations,
    }


def run_benchmarks():
    clean = read_transactions()

    fault_path = ROOT / "data/raw/fault_injected_events.jsonl"

    with fault_path.open(encoding="utf-8-sig") as file:
        faulty = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    results = []

    for size in [1000, 5000, 10000]:
        if size > len(clean):
            continue

        sample = clean[:size]

        result = measure(
            lambda: business_summary(
                prepare_transactions(sample)
            ),
            len(sample),
        )

        result["operation"] = "Business aggregation"
        results.append(result)

    result = measure(
        lambda: detect_records(faulty),
        len(faulty),
    )

    result["operation"] = "Data quality validation"
    results.append(result)

    result = measure(
        read_transactions,
        len(clean),
    )

    result["operation"] = "JSONL file loading"
    results.append(result)

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "environment": "Local Python process",
        "methodology": (
            "One warm-up and five timed repetitions. "
            "Median wall-clock time reported."
        ),
        "limitations": (
            "Component microbenchmarks, not end-to-end "
            "Kafka, Spark or cloud throughput."
        ),
        "results": results,
    }

    destination = (
        ROOT / "outputs/benchmarks/phase09_benchmark.json"
    )

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return report


if __name__ == "__main__":
    print(json.dumps(run_benchmarks(), indent=2))
    print("SUCCESS: Performance benchmarks completed")
