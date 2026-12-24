import json
from pathlib import Path

import numpy as np
import pytest

from src.quality.rule_engine import (
    load_config,
    validate_event,
    detect_records,
    valid_quantity,
    valid_price,
    valid_timestamp
)
from src.quality.quality_scoring import calculate_quality
from src.quality.incident_engine import create_incidents
from src.quality.anomaly_detection import (
    make_features,
    modified_z_scores,
    classification_metrics,
    fit_detector,
    score_records
)


@pytest.fixture
def event():
    return {
        "event_id": "event-001",
        "invoice_id": "INV001",
        "product_id": "P001",
        "description": "Sample product",
        "quantity": 5,
        "unit_price": "10.50",
        "customer_id": None,
        "country": "France",
        "transaction_time": "2009-12-01T10:00:00",
        "ingestion_time": "2026-12-24T10:00:00+00:00",
        "event_type": "SALE",
        "source": "test",
        "source_sheet": "test_sheet",
        "source_row": 2,
        "schema_version": "1.0.0"
    }


def test_valid_event(event):
    assert validate_event(event) == []


@pytest.mark.parametrize(
    "field,value,issue",
    [
        ("invoice_id", None, "MISSING_INVOICE_ID"),
        ("quantity", "INVALID", "INVALID_QUANTITY"),
        ("unit_price", "CORRUPTED", "INVALID_PRICE"),
        ("transaction_time", "BAD", "INVALID_TIMESTAMP"),
        ("schema_version", "99.0.0", "SCHEMA_MISMATCH"),
        ("event_type", "UNKNOWN", "INVALID_EVENT_TYPE")
    ]
)
def test_invalid_event(event, field, value, issue):
    event[field] = value
    assert issue in validate_event(event)


def test_optional_customer(event):
    assert event["customer_id"] is None
    assert validate_event(event) == []


def test_negative_quantity_allowed():
    assert valid_quantity(-5)


def test_fractional_quantity_rejected():
    assert not valid_quantity("2.5")


def test_boolean_quantity_rejected():
    assert not valid_quantity(True)


def test_nan_price_rejected():
    assert not valid_price("NaN")


def test_infinite_price_rejected():
    assert not valid_price("Infinity")


def test_timestamp_validation():
    assert valid_timestamp("2009-12-01T10:00:00")
    assert not valid_timestamp("INVALID")


def test_schema_drift(event):
    event["unexpected_column"] = "value"
    assert "UNEXPECTED_SCHEMA_FIELDS" in validate_event(event)


def test_duplicate_detection(event):
    results = detect_records([event, dict(event)])
    assert results[0]["valid"]
    assert "DUPLICATE_EVENT" in results[1]["issues"]


def test_quality_perfect(event):
    records = [event]
    config = load_config()

    report = calculate_quality(
        records,
        detect_records(records, config),
        config
    )

    assert report["quality_score"] == 100


def test_quality_decreases(event):
    records = [event, dict(event)]
    config = load_config()

    report = calculate_quality(
        records,
        detect_records(records, config),
        config
    )

    assert report["quality_score"] < 100


def test_empty_quality_rejected():
    with pytest.raises(ValueError):
        calculate_quality([], [], load_config())


def test_incident_creation(event):
    event["quantity"] = "INVALID"

    incidents = create_incidents(
        detect_records([event])
    )

    assert incidents[0]["incident_type"] == "INVALID_QUANTITY"
    assert incidents[0]["affected_records"] == 1
    assert incidents[0]["status"] == "OPEN"
    assert not incidents[0]["automatic_recovery_executed"]


def test_feature_shape(event):
    features = make_features([event])
    assert features.shape == (1, 4)
    assert np.isfinite(features).all()


def test_statistical_anomaly():
    reference = np.array([[1.0], [2.0], [3.0]])
    observations = np.array([[2.0], [100.0]])

    scores = modified_z_scores(
        reference, observations
    )

    assert scores[0] == 0
    assert scores[1] > 3.5


def test_constant_feature_safe():
    reference = np.array([[1.0], [1.0], [1.0]])

    scores = modified_z_scores(
        reference, np.array([[1.0]])
    )

    assert np.isfinite(scores).all()


def test_classification_metrics():
    report = classification_metrics(
        [0, 0, 1, 1],
        [0, 0, 1, 1]
    )

    assert report["precision"] == 1
    assert report["recall"] == 1
    assert report["f1_score"] == 1


def test_ml_detector(event):
    records = []

    for index in range(40):
        item = dict(event)
        item["event_id"] = f"event-{index}"
        item["quantity"] = index % 10 + 1
        item["unit_price"] = str(index % 5 + 1)
        records.append(item)

    config = load_config()

    model, reference = fit_detector(
        records, config
    )

    results = score_records(
        model, reference, records[:5], config
    )

    assert len(results) == 5
    assert all(
        np.isfinite(row["isolation_score"])
        for row in results
    )


@pytest.mark.integration
def test_phase06_quality_report():
    report = json.loads(
        Path(
            "outputs/phase06_quality_report.json"
        ).read_text(encoding="utf-8")
    )

    assert report["status"] == "PASS"
    assert all(report["checks"].values())
    assert report["quality"]["total_records"] == 10600
    assert report["quality"]["clean_records"] == 10000


@pytest.mark.integration
def test_phase06_fault_detection():
    report = json.loads(
        Path(
            "outputs/phase06_quality_report.json"
        ).read_text(encoding="utf-8")
    )

    assert len(report["fault_detection"]) == 6

    for fault in report["fault_detection"].values():
        assert fault["matched"] == fault["expected"]


@pytest.mark.integration
def test_phase06_incident_report():
    incidents = json.loads(
        Path(
            "outputs/phase06_incidents.json"
        ).read_text(encoding="utf-8")
    )

    assert len(incidents) >= 6
    assert all(
        incident["status"] == "OPEN"
        for incident in incidents
    )
    assert all(
        not incident["automatic_recovery_executed"]
        for incident in incidents
    )


@pytest.mark.integration
def test_phase06_ml_evaluation():
    report = json.loads(
        Path(
            "outputs/phase06_quality_report.json"
        ).read_text(encoding="utf-8")
    )

    evaluation = report["machine_learning"]["evaluation"]

    assert evaluation["injected_numeric_anomalies"] > 0

    for name in (
        "isolation_forest",
        "statistical_detector"
    ):
        assert 0 <= evaluation[name]["f1_score"] <= 1
