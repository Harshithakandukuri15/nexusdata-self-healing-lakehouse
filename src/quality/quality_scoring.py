from collections import Counter
from src.quality.rule_engine import is_missing


def calculate_quality(records, detections, config):
    total = len(records)

    if total == 0:
        raise ValueError("Cannot score an empty dataset.")

    required = config["required_fields"]

    missing_cells = sum(
        is_missing(event.get(field))
        for event in records
        for field in required
    )

    invalid_records = sum(
        any(
            issue != "DUPLICATE_EVENT"
            for issue in result["issues"]
        )
        for result in detections
    )

    duplicate_records = sum(
        "DUPLICATE_EVENT" in result["issues"]
        for result in detections
    )

    schema_errors = sum(
        any(
            issue in {
                "SCHEMA_MISMATCH",
                "UNEXPECTED_SCHEMA_FIELDS"
            }
            or issue.startswith("INVALID_TYPE_")
            or issue.startswith("MISSING_")
            for issue in result["issues"]
        )
        for result in detections
    )

    metrics = {
        "validity": 100 * (1 - invalid_records / total),
        "uniqueness": 100 * (1 - duplicate_records / total),
        "completeness": 100 * (
            1 - missing_cells / (total * len(required))
        ),
        "schema_conformity": 100 * (
            1 - schema_errors / total
        )
    }

    weights = config["quality_weights"]

    if abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("Quality weights must sum to one.")

    score = sum(
        metrics[name] * weights[name]
        for name in weights
    )

    thresholds = config["quality_thresholds"]

    if score >= thresholds["healthy"]:
        status = "HEALTHY"
    elif score >= thresholds["warning"]:
        status = "WARNING"
    else:
        status = "CRITICAL"

    issue_counts = Counter(
        issue
        for result in detections
        for issue in result["issues"]
    )

    return {
        "total_records": total,
        "clean_records": sum(
            result["valid"] for result in detections
        ),
        "flagged_records": sum(
            not result["valid"] for result in detections
        ),
        "invalid_records": invalid_records,
        "duplicate_records": duplicate_records,
        "missing_required_cells": missing_cells,
        "schema_error_records": schema_errors,
        "metrics": {
            name: round(value, 4)
            for name, value in metrics.items()
        },
        "quality_score": round(score, 4),
        "quality_status": status,
        "issue_counts": dict(sorted(issue_counts.items()))
    }
