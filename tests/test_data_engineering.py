import json
from pathlib import Path
from copy import deepcopy
from collections import Counter

import pandas as pd
import pytest

from src.ingestion.event_generator import (
    generate_event_id,
    normalize_identifier,
    classify_event,
    create_event
)

from src.ingestion.fault_injector import (
    inject_fault
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def sample_event():
    row = pd.Series({
        "Invoice": 489434,
        "StockCode": "85048",
        "Description": "CHRISTMAS GLASS BALL",
        "Quantity": 12,
        "InvoiceDate": pd.Timestamp(
            "2009-12-01 07:45:00"
        ),
        "Price": 6.95,
        "Customer ID": 13085.0,
        "Country": "United Kingdom"
    })

    return create_event(
        row, "Year 2009-2010", 2
    )


def test_event_id_is_deterministic():
    first = generate_event_id("Sheet1", 2)
    second = generate_event_id("Sheet1", 2)

    assert first == second


def test_event_ids_are_unique_for_different_rows():
    first = generate_event_id("Sheet1", 2)
    second = generate_event_id("Sheet1", 3)

    assert first != second


def test_event_id_length():
    event_id = generate_event_id("Sheet1", 2)

    assert len(event_id) == 64


def test_normalize_numeric_identifier():
    assert normalize_identifier(13085.0) == "13085"


def test_normalize_missing_identifier():
    assert normalize_identifier(None) is None


def test_normalize_string_identifier():
    assert normalize_identifier(" 85048 ") == "85048"


def test_sale_classification():
    assert classify_event("489434", 12, 6.95) == "SALE"


def test_cancellation_classification():
    assert classify_event(
        "C489434", -12, 6.95
    ) == "CANCELLATION"


def test_return_classification():
    assert classify_event(
        "489434", -12, 6.95
    ) == "RETURN"


def test_other_classification():
    assert classify_event(
        "489434", 12, 0
    ) == "OTHER"


def test_transaction_schema_mapping(sample_event):

    schema_path = ROOT / "config/transaction_schema.json"

    with schema_path.open(encoding="utf-8") as file:
        schema = json.load(file)

    expected_fields = {
        field["name"] for field in schema["fields"]
    }

    assert set(sample_event.keys()) == expected_fields
    assert len(sample_event) == 15
    assert sample_event["invoice_id"] == "489434"
    assert sample_event["customer_id"] == "13085"
    assert sample_event["unit_price"] == "6.95"
    assert sample_event["quantity"] == 12
    assert sample_event["schema_version"] == "1.0.0"


def test_duplicate_event(sample_event):
    faulty = inject_fault(
        sample_event, "DUPLICATE_EVENT", 0
    )

    assert faulty == sample_event


def test_missing_invoice_id(sample_event):
    faulty = inject_fault(
        sample_event, "MISSING_INVOICE_ID", 0
    )

    assert "invoice_id" not in faulty


def test_invalid_quantity(sample_event):
    faulty = inject_fault(
        sample_event, "INVALID_QUANTITY", 0
    )

    assert faulty["quantity"] == "INVALID"


def test_invalid_price(sample_event):
    faulty = inject_fault(
        sample_event, "INVALID_PRICE", 0
    )

    assert faulty["unit_price"] == "CORRUPTED"


def test_invalid_timestamp(sample_event):
    faulty = inject_fault(
        sample_event, "INVALID_TIMESTAMP", 0
    )

    assert faulty["transaction_time"] == "INVALID_DATE"


def test_schema_mismatch(sample_event):
    faulty = inject_fault(
        sample_event, "SCHEMA_MISMATCH", 0
    )

    assert faulty["schema_version"] == "99.0.0"


def test_original_event_is_preserved(sample_event):
    original = deepcopy(sample_event)

    inject_fault(
        sample_event, "INVALID_QUANTITY", 0
    )

    assert sample_event == original


@pytest.mark.integration
def test_complete_dataset():

    original_path = ROOT / "data/raw/transaction_events.jsonl"

    faulty_path = ROOT / "data/raw/fault_injected_events.jsonl"

    with original_path.open(encoding="utf-8") as file:
        originals = [json.loads(line) for line in file]

    with faulty_path.open(encoding="utf-8") as file:
        combined = [json.loads(line) for line in file]

    assert len(originals) == 10000
    assert len(combined) == 10600

    assert combined[:10000] == originals

    original_ids = {
        event["event_id"] for event in originals
    }

    assert len(original_ids) == 10000

    counts = Counter(
        event["event_id"] for event in combined
    )

    assert len(counts) == 10500

    assert sum(
        count - 1 for count in counts.values()
    ) == 100


@pytest.mark.integration
def test_fault_manifest():

    report_path = ROOT / "outputs/fault_injection_report.json"

    data_path = ROOT / "data/raw/fault_injected_events.jsonl"

    with report_path.open(encoding="utf-8") as file:
        report = json.load(file)

    with data_path.open(encoding="utf-8") as file:
        events = [json.loads(line) for line in file]

    assert report["original_events"] == 10000
    assert report["injected_events"] == 600
    assert report["total_events"] == 10600

    assert len(report["fault_manifest"]) == 600

    expected_counts = {
        "DUPLICATE_EVENT": 100,
        "MISSING_INVOICE_ID": 100,
        "INVALID_QUANTITY": 100,
        "INVALID_PRICE": 100,
        "INVALID_TIMESTAMP": 100,
        "SCHEMA_MISMATCH": 100
    }

    assert report["fault_counts"] == expected_counts

    original_events = {
        event["event_id"]: event
        for event in events[:10000]
    }

    actual_counts = Counter()
    seen_lines = set()

    for item in report["fault_manifest"]:

        line_number = item["output_line"]

        assert 10001 <= line_number <= 10600
        assert line_number not in seen_lines

        seen_lines.add(line_number)

        event = events[line_number - 1]
        fault = item["fault_type"]

        original = original_events[
            item["original_event_id"]
        ]

        assert event["event_id"] == item["injected_event_id"]

        if fault == "DUPLICATE_EVENT":
            assert event == original

        elif fault == "MISSING_INVOICE_ID":
            assert "invoice_id" not in event

        elif fault == "INVALID_QUANTITY":
            assert event["quantity"] == "INVALID"

        elif fault == "INVALID_PRICE":
            assert event["unit_price"] == "CORRUPTED"

        elif fault == "INVALID_TIMESTAMP":
            assert event["transaction_time"] == "INVALID_DATE"

        elif fault == "SCHEMA_MISMATCH":
            assert event["schema_version"] == "99.0.0"

        else:
            pytest.fail(f"Unknown fault: {fault}")

        actual_counts[fault] += 1

    assert actual_counts == expected_counts
