import hashlib
from collections import defaultdict


CAUSES = {
    "DUPLICATE_EVENT": (
        "Repeated event identifier",
        "Investigate producer retries or replay; "
        "verify canonical event before deduplication."
    ),
    "MISSING_INVOICE_ID": (
        "Required invoice field absent",
        "Recover invoice identifier from trusted source."
    ),
    "INVALID_QUANTITY": (
        "Quantity cannot be represented as an integer",
        "Validate original payload and source mapping."
    ),
    "INVALID_PRICE": (
        "Price cannot be represented as a valid decimal",
        "Inspect source price and serialization."
    ),
    "INVALID_TIMESTAMP": (
        "Transaction timestamp cannot be parsed",
        "Inspect timestamp format and source record."
    ),
    "SCHEMA_MISMATCH": (
        "Unexpected schema version",
        "Review schema compatibility before replay."
    ),
    "UNEXPECTED_SCHEMA_FIELDS": (
        "Unexpected payload fields",
        "Review schema contract and producer changes."
    )
}


def create_incidents(detections):
    groups = defaultdict(list)

    for result in detections:
        for issue in result["issues"]:
            groups[issue].append(result)

    incidents = []

    for issue, affected in sorted(groups.items()):
        cause, action = CAUSES.get(
            issue,
            (
                "Data contract validation failed",
                "Inspect source record and validation evidence."
            )
        )

        evidence = [
            {
                "event_id": row["event_id"],
                "row_index": row["row_index"]
            }
            for row in affected[:10]
        ]

        identity = (
            issue + "|" + "|".join(
                str(row["event_id"])
                for row in affected
            )
        )

        incident_id = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()[:16]

        severity = (
            "HIGH"
            if issue in {
                "SCHEMA_MISMATCH",
                "INVALID_PRICE",
                "MISSING_EVENT_ID"
            }
            else "MEDIUM"
        )

        incidents.append({
            "incident_id": incident_id,
            "incident_type": issue,
            "severity": severity,
            "affected_records": len(affected),
            "observed_condition": cause,
            "root_cause_status": "HYPOTHESIS_REQUIRES_VERIFICATION",
            "recommended_action": action,
            "evidence": evidence,
            "status": "OPEN",
            "automatic_recovery_executed": False
        })

    return incidents
