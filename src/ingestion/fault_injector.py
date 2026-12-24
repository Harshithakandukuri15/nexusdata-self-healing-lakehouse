import json
import random
import hashlib
from pathlib import Path
from collections import Counter
from copy import deepcopy


INPUT = Path("data/raw/transaction_events.jsonl")
OUTPUT = Path("data/raw/fault_injected_events.jsonl")
REPORT = Path("outputs/fault_injection_report.json")

SEED = 42
FAULTS_PER_TYPE = 100

FAULT_TYPES = [
    "DUPLICATE_EVENT",
    "MISSING_INVOICE_ID",
    "INVALID_QUANTITY",
    "INVALID_PRICE",
    "INVALID_TIMESTAMP",
    "SCHEMA_MISMATCH"
]


def inject_fault(event, fault_type, index):
    faulty_event = deepcopy(event)

    if fault_type == "DUPLICATE_EVENT":
        return faulty_event

    identity = (
        f"{event['event_id']}|{fault_type}|{index}"
    )

    faulty_event["event_id"] = hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()

    if fault_type == "MISSING_INVOICE_ID":
        faulty_event.pop("invoice_id", None)

    elif fault_type == "INVALID_QUANTITY":
        faulty_event["quantity"] = "INVALID"

    elif fault_type == "INVALID_PRICE":
        faulty_event["unit_price"] = "CORRUPTED"

    elif fault_type == "INVALID_TIMESTAMP":
        faulty_event["transaction_time"] = "INVALID_DATE"

    elif fault_type == "SCHEMA_MISMATCH":
        faulty_event["schema_version"] = "99.0.0"

    return faulty_event


def main():
    rng = random.Random(SEED)

    print("=" * 60)
    print("NEXUSDATA - CONTROLLED FAILURE INJECTION")
    print("=" * 60)

    with INPUT.open("r", encoding="utf-8") as file:
        original_events = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    required = len(FAULT_TYPES) * FAULTS_PER_TYPE

    if len(original_events) < required:
        raise ValueError("Not enough source events")

    sampled_events = rng.sample(
        original_events, required
    )

    faulty_events = []
    fault_counts = Counter()
    fault_manifest = []

    for fault_index, fault_type in enumerate(FAULT_TYPES):

        for index in range(FAULTS_PER_TYPE):

            position = (
                fault_index * FAULTS_PER_TYPE + index
            )

            original = sampled_events[position]

            faulty = inject_fault(
                original, fault_type, index
            )

            faulty_events.append(faulty)
            fault_counts[fault_type] += 1

            fault_manifest.append({
                "fault_type": fault_type,
                "original_event_id": original["event_id"],
                "injected_event_id": faulty["event_id"],
                "output_line": (
                    len(original_events) + len(faulty_events)
                )
            })

    combined_events = original_events + faulty_events

    with OUTPUT.open("w", encoding="utf-8") as file:
        for event in combined_events:
            file.write(
                json.dumps(
                    event,
                    ensure_ascii=False,
                    allow_nan=False
                ) + "\n"
            )

    report = {
        "random_seed": SEED,
        "original_events": len(original_events),
        "injected_events": len(faulty_events),
        "total_events": len(combined_events),
        "fault_counts": dict(fault_counts),
        "injection_percentage": round(
            len(faulty_events) /
            len(combined_events) * 100, 2
        ),
        "fault_manifest": fault_manifest
    }

    with REPORT.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nOriginal events:", len(original_events))
    print("Injected events:", len(faulty_events))
    print("Total events:", len(combined_events))

    print("\n========== FAILURE SUMMARY ==========")

    for fault_type, count in fault_counts.items():
        print(fault_type, ":", count)

    print("\nInjection percentage:",
          report["injection_percentage"], "%")

    print("Output file:", OUTPUT)
    print("Report file:", REPORT)

    print("\nSUCCESS: Fault injection completed.")


if __name__ == "__main__":
    main()
