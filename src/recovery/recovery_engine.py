import json
from pathlib import Path

from src.quality.rule_engine import validate_event

from src.recovery.trusted_source import (
    source_identity,
    canonical_json,
    payload_hash
)


CONFIG = Path("config/recovery_policies.json")


def load_policies():
    return json.loads(
        CONFIG.read_text(encoding="utf-8-sig")
    )


def unresolved(event, issues, reason):
    return {
        "input_event_id": event.get("event_id"),
        "canonical_event_id": None,
        "issues": sorted(issues),
        "status": "UNRESOLVED",
        "reason": reason,
        "recovered_event": None
    }


def recover_event(event, issues, source_index, config=None):
    config = config or load_policies()

    issues = sorted(set(issues))

    if not config["automatic_recovery_enabled"]:
        return unresolved(
            event, issues, "Automatic recovery disabled."
        )

    if not issues:
        return unresolved(
            event, issues, "No recovery required."
        )

    policies = config["policies"]

    if any(issue not in policies for issue in issues):
        return unresolved(
            event, issues, "Unsupported recovery policy."
        )

    trusted = source_index.get(
        source_identity(event)
    )

    if trusted is None:
        return unresolved(
            event, issues, "Trusted source not found."
        )

    if issues == ["DUPLICATE_EVENT"]:
        if canonical_json(event) != canonical_json(trusted):
            return unresolved(
                event,
                issues,
                "Duplicate identifier has conflicting payload."
            )

        return {
            "input_event_id": event.get("event_id"),
            "canonical_event_id": trusted["event_id"],
            "issues": issues,
            "status": "DUPLICATE_SUPPRESSED",
            "reason": "Exact trusted payload match.",
            "recovered_event": None,
            "trusted_payload_hash": payload_hash(trusted)
        }

    if "DUPLICATE_EVENT" in issues:
        return unresolved(
            event,
            issues,
            "Conflicting duplicate requires investigation."
        )

    repair_fields = set()

    for issue in issues:
        policy = policies[issue]

        if policy["action"] != "RESTORE_FIELD":
            return unresolved(
                event, issues, "Unsupported recovery action."
            )

        repair_fields.add(policy["field"])

    # The injected corrupt records have new event IDs.
    # Canonical identity is restored from trusted lineage.

    permitted_differences = repair_fields | {"event_id"}

    for field in set(event) | set(trusted):
        if field in permitted_differences:
            continue

        if (
            field not in event
            or field not in trusted
            or event[field] != trusted[field]
        ):
            return unresolved(
                event,
                issues,
                f"Unexpected difference in field: {field}"
            )

    repaired = dict(event)

    for field in repair_fields:
        repaired[field] = trusted[field]

    repaired["event_id"] = trusted["event_id"]

    if validate_event(repaired):
        return unresolved(
            event, issues, "Repaired event failed validation."
        )

    if canonical_json(repaired) != canonical_json(trusted):
        return unresolved(
            event,
            issues,
            "Repaired payload does not match trusted source."
        )

    return {
        "input_event_id": event.get("event_id"),
        "canonical_event_id": trusted["event_id"],
        "issues": issues,
        "status": "REPAIRED",
        "reason": "Verified field restoration.",
        "repaired_fields": sorted(repair_fields),
        "input_payload_hash": payload_hash(event),
        "trusted_payload_hash": payload_hash(trusted),
        "recovered_event": repaired
    }
