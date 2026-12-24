import json
import hashlib
from pathlib import Path
from collections import Counter

from src.quality.rule_engine import validate_event


def read_jsonl(path):
    return [
        json.loads(line)
        for line in Path(path).read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.strip()
    ]


def canonical_json(event):
    return json.dumps(
        event,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )


def payload_hash(event):
    return hashlib.sha256(
        canonical_json(event).encode("utf-8")
    ).hexdigest()


def source_identity(event):
    return (
        event.get("source"),
        event.get("source_sheet"),
        event.get("source_row")
    )


def build_source_index(records):
    index = {}
    event_ids = set()

    for event in records:
        if validate_event(event):
            raise ValueError(
                "Trusted source contains invalid records."
            )

        identity = source_identity(event)
        event_id = event["event_id"]

        if identity in index:
            raise ValueError(
                "Ambiguous trusted source identity."
            )

        if event_id in event_ids:
            raise ValueError(
                "Duplicate trusted source event identifier."
            )

        index[identity] = event
        event_ids.add(event_id)

    return index


def reconcile_payloads(expected, actual):
    expected_counts = Counter(
        payload_hash(event) for event in expected
    )

    actual_counts = Counter(
        payload_hash(event) for event in actual
    )

    missing = sum(
        (expected_counts - actual_counts).values()
    )

    unexpected = sum(
        (actual_counts - expected_counts).values()
    )

    return {
        "expected_records": len(expected),
        "actual_records": len(actual),
        "missing_payloads": missing,
        "unexpected_payloads": unexpected,
        "unique_event_ids": len({
            event["event_id"] for event in actual
        }),
        "passed": (
            missing == 0
            and unexpected == 0
        )
    }
