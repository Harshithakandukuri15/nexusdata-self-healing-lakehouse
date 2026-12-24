import json
from pathlib import Path

import pytest

from src.quality.rule_engine import validate_event

from src.recovery.trusted_source import (
    build_source_index,
    source_identity,
    payload_hash,
    reconcile_payloads
)

from src.recovery.recovery_engine import (
    recover_event,
    load_policies
)

from src.recovery.incident_lifecycle import (
    resolve_incidents
)


@pytest.fixture
def event():
    return {
        "event_id": "original-event-001",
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


def test_trusted_source_index(event):
    index = build_source_index([event])

    assert index[source_identity(event)] == event


def test_duplicate_trusted_source_rejected(event):
    with pytest.raises(ValueError):
        build_source_index([event, dict(event)])


def test_invalid_trusted_source_rejected(event):
    event["quantity"] = "INVALID"

    with pytest.raises(ValueError):
        build_source_index([event])


def test_payload_hash_deterministic(event):
    assert payload_hash(event) == payload_hash(
        dict(reversed(list(event.items())))
    )


def test_payload_hash_detects_change(event):
    modified = dict(event)
    modified["quantity"] = 100

    assert payload_hash(event) != payload_hash(modified)


@pytest.mark.parametrize(
    "field,value,issue",
    [
        ("invoice_id", None, "MISSING_INVOICE_ID"),
        ("quantity", "INVALID", "INVALID_QUANTITY"),
        ("unit_price", "CORRUPTED", "INVALID_PRICE"),
        ("transaction_time", "BAD", "INVALID_TIMESTAMP"),
        ("schema_version", "99.0.0", "SCHEMA_MISMATCH")
    ]
)
def test_supported_recovery(event, field, value, issue):
    damaged = dict(event)
    damaged["event_id"] = "injected-fault"
    damaged[field] = value

    result = recover_event(
        damaged,
        [issue],
        build_source_index([event])
    )

    assert result["status"] == "REPAIRED"
    assert result["recovered_event"] == event
    assert validate_event(
        result["recovered_event"]
    ) == []


def test_missing_field_recovery(event):
    damaged = dict(event)
    damaged.pop("invoice_id")

    result = recover_event(
        damaged,
        ["MISSING_INVOICE_ID"],
        build_source_index([event])
    )

    assert result["status"] == "REPAIRED"


def test_duplicate_suppression(event):
    result = recover_event(
        dict(event),
        ["DUPLICATE_EVENT"],
        build_source_index([event])
    )

    assert result["status"] == "DUPLICATE_SUPPRESSED"
    assert result["recovered_event"] is None


def test_conflicting_duplicate_rejected(event):
    damaged = dict(event)
    damaged["quantity"] = 100

    result = recover_event(
        damaged,
        ["DUPLICATE_EVENT"],
        build_source_index([event])
    )

    assert result["status"] == "UNRESOLVED"


def test_unknown_fault_rejected(event):
    result = recover_event(
        event,
        ["UNKNOWN_FAULT"],
        build_source_index([event])
    )

    assert result["status"] == "UNRESOLVED"


def test_ml_anomaly_not_auto_repaired(event):
    result = recover_event(
        event,
        ["ML_ANOMALY"],
        build_source_index([event])
    )

    assert result["status"] == "UNRESOLVED"


def test_missing_trusted_source(event):
    result = recover_event(
        event,
        ["INVALID_QUANTITY"],
        {}
    )

    assert result["status"] == "UNRESOLVED"


def test_unexpected_payload_change_rejected(event):
    damaged = dict(event)
    damaged["quantity"] = "INVALID"
    damaged["country"] = "Unknown"

    result = recover_event(
        damaged,
        ["INVALID_QUANTITY"],
        build_source_index([event])
    )

    assert result["status"] == "UNRESOLVED"


def test_recovery_disabled(event):
    config = load_policies()
    config["automatic_recovery_enabled"] = False

    result = recover_event(
        event,
        ["INVALID_QUANTITY"],
        build_source_index([event]),
        config
    )

    assert result["status"] == "UNRESOLVED"


def test_recovery_does_not_mutate_input(event):
    damaged = dict(event)
    damaged["quantity"] = "INVALID"

    original = dict(damaged)

    recover_event(
        damaged,
        ["INVALID_QUANTITY"],
        build_source_index([event])
    )

    assert damaged == original


def test_no_issue_requires_no_recovery(event):
    result = recover_event(
        event,
        [],
        build_source_index([event])
    )

    assert result["status"] == "UNRESOLVED"


def test_reconciliation_exact_match(event):
    result = reconcile_payloads(
        [event], [dict(event)]
    )

    assert result["passed"]


def test_reconciliation_detects_missing(event):
    result = reconcile_payloads([event], [])

    assert result["missing_payloads"] == 1
    assert not result["passed"]


def test_reconciliation_detects_duplicate(event):
    result = reconcile_payloads(
        [event],
        [event, dict(event)]
    )

    assert result["unexpected_payloads"] == 1
    assert not result["passed"]


def test_incident_resolution():
    incidents = [{
        "incident_type": "INVALID_PRICE",
        "affected_records": 1,
        "status": "OPEN"
    }]

    results = [{
        "issues": ["INVALID_PRICE"],
        "status": "REPAIRED"
    }]

    resolved = resolve_incidents(
        incidents, results, True
    )

    assert resolved[0]["status"] == "RESOLVED"


def test_incident_requires_verification():
    incidents = [{
        "incident_type": "INVALID_PRICE",
        "affected_records": 1,
        "status": "OPEN"
    }]

    results = [{
        "issues": ["INVALID_PRICE"],
        "status": "REPAIRED"
    }]

    resolved = resolve_incidents(
        incidents, results, False
    )

    assert resolved[0]["status"] == "REQUIRES_REVIEW"


def test_unresolved_incident_remains_open():
    incidents = [{
        "incident_type": "INVALID_PRICE",
        "affected_records": 1,
        "status": "OPEN"
    }]

    results = [{
        "issues": ["INVALID_PRICE"],
        "status": "UNRESOLVED"
    }]

    resolved = resolve_incidents(
        incidents, results, True
    )

    assert resolved[0]["status"] == "REQUIRES_REVIEW"


def load_report():
    return json.loads(
        Path(
            "outputs/phase07_recovery_report.json"
        ).read_text(encoding="utf-8")
    )


@pytest.mark.integration
def test_recovery_report_passed():
    report = load_report()

    assert report["status"] == "PASS"
    assert all(report["checks"].values())


@pytest.mark.integration
def test_repaired_records():
    report = load_report()

    assert report["repaired_records"] == 500
    assert report["duplicates_suppressed"] == 100
    assert report["unresolved_records"] == 0


@pytest.mark.integration
def test_failure_recovery():
    simulation = load_report()["failure_simulation"]

    assert simulation["records_after_failure"] == 9900
    assert simulation["records_detected_missing"] == 100
    assert simulation["records_after_recovery"] == 10000


@pytest.mark.integration
def test_recovery_idempotency():
    report = load_report()

    assert report[
        "repeated_recovery_integrity"
    ]["passed"]


@pytest.mark.integration
def test_rollback_integrity():
    report = load_report()

    assert report["rollback_integrity"]["passed"]


@pytest.mark.integration
def test_original_lakehouse_preserved():
    report = load_report()

    assert (
        report["original_delta_versions_before"]
        == report["original_delta_versions_after"]
    )


@pytest.mark.integration
def test_incident_lifecycle():
    report = load_report()

    assert report["incidents_total"] > 0

    assert (
        report["incidents_total"]
        == report["incidents_resolved"]
    )


@pytest.mark.integration
def test_recovery_audit():
    audit = json.loads(
        Path(
            "outputs/phase07_recovery_audit.json"
        ).read_text(encoding="utf-8")
    )

    assert len(audit) == 600

    assert all(
        "kafka_partition" in result
        and "kafka_offset" in result
        for result in audit
    )
