import json
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime

CONFIG_PATH = Path("config/quality_rules.json")


def load_config():
    return json.loads(
        CONFIG_PATH.read_text(encoding="utf-8-sig")
    )


def is_missing(value):
    return value is None or (
        isinstance(value, str) and not value.strip()
    )


def valid_quantity(value):
    try:
        if isinstance(value, bool):
            return False

        number = Decimal(str(value))

        return (
            number.is_finite()
            and number == number.to_integral_value()
            and -(2 ** 31) <= number <= 2 ** 31 - 1
        )
    except (InvalidOperation, ValueError, TypeError):
        return False


def valid_price(value):
    try:
        if isinstance(value, bool):
            return False

        number = Decimal(str(value))

        return (
            number.is_finite()
            and abs(number) < Decimal("100000000000000")
        )
    except (InvalidOperation, ValueError, TypeError):
        return False


def valid_timestamp(value):
    try:
        if not isinstance(value, str):
            return False

        datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        return "T" in value or " " in value
    except (ValueError, TypeError):
        return False


def validate_event(event, config=None):
    config = config or load_config()
    issues = set()

    required = set(config["required_fields"])
    optional = set(config["optional_fields"])
    expected = required | optional

    for field in required:
        if is_missing(event.get(field)):
            issues.add(f"MISSING_{field.upper()}")

    if not valid_quantity(event.get("quantity")):
        issues.add("INVALID_QUANTITY")

    if not valid_price(event.get("unit_price")):
        issues.add("INVALID_PRICE")

    if not valid_timestamp(event.get("transaction_time")):
        issues.add("INVALID_TIMESTAMP")

    if not valid_timestamp(event.get("ingestion_time")):
        issues.add("INVALID_INGESTION_TIMESTAMP")

    if (
        event.get("schema_version")
        != config["expected_schema_version"]
    ):
        issues.add("SCHEMA_MISMATCH")

    if (
        event.get("event_type")
        not in config["allowed_event_types"]
    ):
        issues.add("INVALID_EVENT_TYPE")

    for field in (
        "event_id", "invoice_id", "product_id",
        "country", "source", "source_sheet"
    ):
        value = event.get(field)

        if not is_missing(value) and not isinstance(value, str):
            issues.add(f"INVALID_TYPE_{field.upper()}")

    source_row = event.get("source_row")

    if (
        not isinstance(source_row, int)
        or isinstance(source_row, bool)
        or source_row < 2
    ):
        issues.add("INVALID_SOURCE_ROW")

    if set(event) - expected:
        issues.add("UNEXPECTED_SCHEMA_FIELDS")

    return sorted(issues)


def detect_records(records, config=None):
    config = config or load_config()

    seen = set()
    results = []

    for index, event in enumerate(records):
        issues = validate_event(event, config)
        event_id = event.get("event_id")

        if isinstance(event_id, str) and event_id.strip():
            if event_id in seen:
                issues.append("DUPLICATE_EVENT")

            seen.add(event_id)

        results.append({
            "row_index": index,
            "event_id": event_id,
            "issues": sorted(set(issues)),
            "valid": not issues
        })

    return results
