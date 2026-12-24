from collections import defaultdict
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def resolve_incidents(
    incidents,
    recovery_results,
    verified
):
    grouped = defaultdict(list)

    for result in recovery_results:
        for issue in result["issues"]:
            grouped[issue].append(result)

    resolved = []

    for incident in incidents:
        item = dict(incident)

        issue = incident["incident_type"]

        results = grouped.get(issue, [])

        successful = sum(
            result["status"] in {
                "REPAIRED",
                "DUPLICATE_SUPPRESSED"
            }
            for result in results
        )

        expected = incident["affected_records"]

        complete = (
            verified
            and expected > 0
            and len(results) == expected
            and successful == expected
        )

        item["recovery_attempted_at"] = utc_now()
        item["recovery_attempted_records"] = len(results)
        item["recovery_successful_records"] = successful
        item["recovery_unresolved_records"] = (
            expected - successful
        )

        item["status"] = (
            "RESOLVED" if complete
            else "REQUIRES_REVIEW"
        )

        item["automatic_recovery_executed"] = bool(results)

        item["resolution_scope"] = (
            "ISOLATED_RECOVERY_SANDBOX"
        )

        item["post_recovery_verified"] = bool(verified)

        item["resolved_at"] = (
            utc_now() if complete else None
        )

        resolved.append(item)

    return resolved
