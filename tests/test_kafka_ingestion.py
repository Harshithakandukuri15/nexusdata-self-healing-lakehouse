import json

from pathlib import Path
from collections import Counter

import pytest

from src.quality.reconciliation import (
    event_hash,
    read_jsonl
)


def test_hash_deterministic():

    event = {"event_id": "abc", "quantity": 10}

    assert event_hash(event) == event_hash(event)


def test_hash_field_order_independent():

    first = {"event_id": "abc", "quantity": 10}

    second = {"quantity": 10, "event_id": "abc"}

    assert event_hash(first) == event_hash(second)


def test_hash_detects_modified_quantity():

    first = {"event_id": "abc", "quantity": 10}

    second = {"event_id": "abc", "quantity": 20}

    assert event_hash(first) != event_hash(second)


def test_hash_detects_missing_field():

    first = {"event_id": "abc", "quantity": 10}

    second = {"event_id": "abc"}

    assert event_hash(first) != event_hash(second)


def test_hash_length():

    assert len(event_hash({"event_id": "abc"})) == 64


def test_duplicate_frequency_preserved():

    event = {"event_id": "abc", "quantity": 10}

    source = Counter([
        event_hash(event),
        event_hash(event)
    ])

    destination = Counter([
        event_hash(event)
    ])

    assert source != destination

    assert sum(
        (source - destination).values()
    ) == 1


def test_jsonl_reader(tmp_path):

    path = tmp_path / "events.jsonl"

    path.write_text(
        '{"event_id":"1"}\n\n{"event_id":"2"}\n',
        encoding="utf-8"
    )

    events = read_jsonl(path)

    assert len(events) == 2

    assert events[0]["event_id"] == "1"

    assert events[1]["event_id"] == "2"


def test_kafka_configuration():

    config = json.loads(
        Path("config/kafka_config.json").read_text(
            encoding="utf-8"
        )
    )

    assert config["bootstrap_servers"] == "localhost:9092"

    assert config["partitions"] == 3

    assert config["replication_factor"] == 1

    assert config["producer"]["acks"] == "all"

    assert config["producer"]["enable.idempotence"] is True

    assert config["consumer"]["enable.auto.commit"] is False


def test_kafka_infrastructure_files():

    assert Path(
        "infrastructure/docker-compose.yml"
    ).is_file()

    assert Path(
        "src/ingestion/kafka_producer.py"
    ).is_file()

    assert Path(
        "src/ingestion/kafka_consumer.py"
    ).is_file()

    assert Path(
        "scripts/verify_kafka.py"
    ).is_file()


@pytest.mark.integration
def test_producer_benchmark():

    report = json.loads(
        Path(
            "outputs/kafka_producer_report.json"
        ).read_text(encoding="utf-8")
    )

    assert report["submitted_events"] == 10600

    assert report["delivered_events"] == 10600

    assert report["failed_events"] == 0

    assert report["pending_events"] == 0

    assert report["delivery_success_percentage"] == 100.0

    assert sum(
        report["partition_distribution"].values()
    ) == 10600


@pytest.mark.integration
def test_consumer_benchmark():

    report = json.loads(
        Path(
            "outputs/kafka_consumer_report.json"
        ).read_text(encoding="utf-8")
    )

    assert report["received_events"] == 10600

    assert report["unique_event_ids"] == 10500

    assert sum(
        report["partition_distribution"].values()
    ) == 10600

    records = read_jsonl(
        Path("data/raw/kafka_consumed_events.jsonl")
    )

    assert len(records) == 10600

    ids = Counter(
        record["event"]["event_id"]
        for record in records
    )

    assert sum(
        count - 1 for count in ids.values()
    ) == 100


@pytest.mark.integration
def test_end_to_end_reconciliation():

    report = json.loads(
        Path(
            "outputs/kafka_reconciliation_report.json"
        ).read_text(encoding="utf-8")
    )

    assert report["status"] == "PASS"

    assert report["source_events"] == 10600

    assert report["consumed_events"] == 10600

    assert report["matched_payloads"] == 10600

    assert report["payload_match_percentage"] == 100.0

    assert report["missing_payloads"] == 0

    assert report["unexpected_payloads"] == 0

    assert report["repeated_kafka_offsets"] == 0

    assert report["missing_kafka_offsets"] == 0

    assert report["unexpected_kafka_offsets"] == 0

    assert report["checks_passed"] == 10

    assert all(report["checks"].values())

    source = read_jsonl(
        Path("data/raw/fault_injected_events.jsonl")
    )

    consumed = read_jsonl(
        Path("data/raw/kafka_consumed_events.jsonl")
    )

    assert Counter(
        event_hash(event) for event in source
    ) == Counter(
        event_hash(record["event"])
        for record in consumed
    )
