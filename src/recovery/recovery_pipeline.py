import json
import time
import random

from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from delta.tables import DeltaTable

from pyspark.sql import functions as F

from src.lakehouse.delta_session import create_delta_session

from src.quality.rule_engine import detect_records

from src.recovery.trusted_source import (
    read_jsonl,
    build_source_index,
    reconcile_payloads,
    canonical_json
)

from src.recovery.recovery_engine import (
    load_policies,
    recover_event
)

from src.recovery.incident_lifecycle import (
    resolve_incidents
)

from src.recovery.delta_recovery import (
    create_sandbox,
    read_events,
    latest_version,
    merge_events,
    restore_version,
    verify_sandbox
)


OUTPUT = Path("outputs")

BRONZE = Path("data/lakehouse/bronze/transactions")
SILVER = Path("data/lakehouse/silver/transactions")
QUARANTINE = Path("data/lakehouse/quarantine/transactions")


def load_json(name):
    return json.loads(
        (OUTPUT / name).read_text(
            encoding="utf-8-sig"
        )
    )


def save_json(name, data):
    (OUTPUT / name).write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
            default=str
        ),
        encoding="utf-8"
    )


def main():
    start = time.perf_counter()

    config = load_policies()

    trusted = read_jsonl(
        config["trusted_source"]
    )

    source_index = build_source_index(trusted)

    wrapped = read_jsonl(
        OUTPUT / "phase06_bronze_events.jsonl"
    )

    records = [
        row["event"] for row in wrapped
    ]

    previous_detections = load_json(
        "phase06_rule_detections.json"
    )

    incidents = load_json(
        "phase06_incidents.json"
    )

    detections = detect_records(records)

    if len(detections) != len(previous_detections):
        raise RuntimeError(
            "Phase 6 detection count changed."
        )

    for current, previous, source in zip(
        detections,
        previous_detections,
        wrapped
    ):
        for key in (
            "row_index",
            "event_id",
            "issues",
            "valid"
        ):
            if current[key] != previous[key]:
                raise RuntimeError(
                    "Phase 6 detection evidence changed."
                )

        if (
            previous["kafka_partition"]
            != source["kafka_partition"]
            or previous["kafka_offset"]
            != source["kafka_offset"]
        ):
            raise RuntimeError(
                "Kafka lineage mismatch."
            )

    clean = []
    results = []

    recovery_start = time.perf_counter()

    for event, detection, source in zip(
        records, detections, wrapped
    ):
        if detection["valid"]:
            clean.append(event)
            continue

        result = recover_event(
            event,
            detection["issues"],
            source_index,
            config
        )

        result["row_index"] = detection["row_index"]
        result["kafka_partition"] = source["kafka_partition"]
        result["kafka_offset"] = source["kafka_offset"]

        results.append(result)

    decision_seconds = round(
        time.perf_counter() - recovery_start,
        6
    )

    status_counts = Counter(
        result["status"] for result in results
    )

    repaired = [
        result["recovered_event"]
        for result in results
        if result["status"] == "REPAIRED"
    ]

    unresolved = [
        result for result in results
        if result["status"] == "UNRESOLVED"
    ]

    clean_integrity = reconcile_payloads(
        trusted, clean
    )

    if not clean_integrity["passed"]:
        raise RuntimeError(
            "Clean baseline does not match trusted source."
        )

    # Fault manifest is evaluation-only.
    # It is not used to identify recovery targets.

    manifest = load_json(
        "fault_injection_report.json"
    )

    expected_repairs = {
        row["injected_event_id"]: row["original_event_id"]
        for row in manifest["fault_manifest"]
        if row["fault_type"] != "DUPLICATE_EVENT"
    }

    actual_repairs = {
        result["input_event_id"]:
        result["canonical_event_id"]
        for result in results
        if result["status"] == "REPAIRED"
    }

    repair_mapping_verified = (
        expected_repairs == actual_repairs
    )

    print("Trusted records:", len(trusted))
    print("Clean baseline:", len(clean))
    print("Recovery decisions:", dict(status_counts))

    spark = create_delta_session(
        "NexusData-Self-Healing"
    )

    try:
        protected_paths = {
            "bronze": BRONZE,
            "silver": SILVER,
            "quarantine": QUARANTINE
        }

        original_versions = {
            name: latest_version(spark, path)
            for name, path in protected_paths.items()
        }

        silver_rows = spark.read.format("delta").load(
            SILVER.resolve().as_uri()
        ).select("raw_payload").collect()

        silver_events = [
            json.loads(row.raw_payload)
            for row in silver_rows
        ]

        silver_integrity = reconcile_payloads(
            trusted, silver_events
        )

        if not silver_integrity["passed"]:
            raise RuntimeError(
                "Existing Silver data does not match "
                "trusted source."
            )

        # Create an isolated recovery table.
        # Existing lakehouse tables remain read-only.

        sandbox = create_sandbox(
            spark, silver_events
        )

        baseline_version = latest_version(
            spark, sandbox
        )

        baseline_integrity = verify_sandbox(
            spark, sandbox, trusted
        )

        # Replaying repaired events must not create
        # new business transactions.

        merge_events(
            spark, sandbox, repaired
        )

        repaired_replay_integrity = verify_sandbox(
            spark, sandbox, trusted
        )

        # Controlled failure simulation.
        # Delete records only from the isolated sandbox.

        simulation = config["failure_simulation"]

        rng = random.Random(
            simulation["random_state"]
        )

        ordered = sorted(
            trusted,
            key=lambda event: event["event_id"]
        )

        missing_records = rng.sample(
            ordered,
            simulation["records_to_remove"]
        )

        missing_ids = [
            event["event_id"]
            for event in missing_records
        ]

        before_failure_version = latest_version(
            spark, sandbox
        )

        table = DeltaTable.forPath(
            spark, sandbox.as_uri()
        )

        table.delete(
            F.col("event_id").isin(missing_ids)
        )

        damaged_version = latest_version(
            spark, sandbox
        )

        damaged_records = read_events(
            spark, sandbox
        )

        damaged_integrity = reconcile_payloads(
            trusted, damaged_records
        )

        # Detect actual missing IDs from trusted-source
        # reconciliation, not the simulation's delete list.

        present_ids = {
            event["event_id"]
            for event in damaged_records
        }

        detected_missing = [
            event for event in trusted
            if event["event_id"] not in present_ids
        ]

        recovery_timer = time.perf_counter()

        merge_events(
            spark, sandbox, detected_missing
        )

        recovered_integrity = verify_sandbox(
            spark, sandbox, trusted
        )

        recovery_seconds = round(
            time.perf_counter() - recovery_timer,
            6
        )

        recovered_version = latest_version(
            spark, sandbox
        )

        # Repeat recovery to demonstrate idempotency.

        merge_events(
            spark, sandbox, detected_missing
        )

        repeated_integrity = verify_sandbox(
            spark, sandbox, trusted
        )

        # Verify historical access to the damaged state.

        historical_damaged = read_events(
            spark, sandbox,
            version=damaged_version
        )

        historical_integrity = reconcile_payloads(
            trusted, historical_damaged
        )

        # Test transactional rollback in the sandbox.

        restore_version(
            spark, sandbox,
            before_failure_version
        )

        rollback_integrity = verify_sandbox(
            spark, sandbox, trusted
        )

        final_version = latest_version(
            spark, sandbox
        )

        final_versions = {
            name: latest_version(spark, path)
            for name, path in protected_paths.items()
        }

        history = [
            row.asDict(recursive=True)
            for row in DeltaTable.forPath(
                spark, sandbox.as_uri()
            ).history().collect()
        ]

        expected_missing = simulation[
            "records_to_remove"
        ]

        checks = {
            "trusted_source_count": len(trusted) == 10000,
            "input_count": len(records) == 10600,
            "clean_baseline_integrity": clean_integrity["passed"],
            "silver_integrity": silver_integrity["passed"],
            "all_faults_accounted_for": len(results) == 600,
            "corrupted_records_repaired": (
                status_counts["REPAIRED"] == 500
            ),
            "duplicates_suppressed": (
                status_counts["DUPLICATE_SUPPRESSED"] == 100
            ),
            "no_unresolved_known_faults": len(unresolved) == 0,
            "repair_mapping_verified": repair_mapping_verified,
            "baseline_integrity": baseline_integrity["passed"],
            "repaired_replay_idempotent": (
                repaired_replay_integrity["passed"]
            ),
            "failure_simulation_verified": (
                damaged_integrity["missing_payloads"]
                == expected_missing
                and damaged_integrity["unexpected_payloads"] == 0
            ),
            "missing_records_detected": (
                {event["event_id"] for event in detected_missing}
                == set(missing_ids)
            ),
            "recovery_integrity": recovered_integrity["passed"],
            "repeated_recovery_idempotent": (
                repeated_integrity["passed"]
            ),
            "historical_version_verified": (
                historical_integrity["missing_payloads"]
                == expected_missing
                and historical_integrity["unexpected_payloads"] == 0
            ),
            "rollback_integrity": rollback_integrity["passed"],
            "final_unique_event_count": (
                rollback_integrity["unique_event_ids"] == 10000
            ),
            "original_delta_versions_unchanged": (
                original_versions == final_versions
            )
        }

        verified = all(checks.values())

        resolved_incidents = resolve_incidents(
            incidents,
            results,
            verified
        )

        checks["incidents_resolved"] = (
            len(resolved_incidents) > 0
            and all(
                incident["status"] == "RESOLVED"
                for incident in resolved_incidents
            )
        )

        successful_decisions = (
            status_counts["REPAIRED"]
            + status_counts["DUPLICATE_SUPPRESSED"]
        )

        report = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "engine_version": config["engine_version"],
            "spark_version": spark.version,
            "recovery_scope": "ISOLATED_SANDBOX",
            "sandbox_path": str(sandbox),
            "input_records": len(records),
            "trusted_records": len(trusted),
            "clean_records": len(clean),
            "faulty_records": len(results),
            "repaired_records": status_counts["REPAIRED"],
            "duplicates_suppressed": (
                status_counts["DUPLICATE_SUPPRESSED"]
            ),
            "unresolved_records": len(unresolved),
            "recovery_decision_success_rate": round(
                100 * successful_decisions / len(results),
                4
            ),
            "decision_execution_seconds": decision_seconds,
            "failure_simulation": {
                "records_removed": expected_missing,
                "records_detected_missing": len(detected_missing),
                "records_before_failure": len(trusted),
                "records_after_failure": len(damaged_records),
                "records_after_recovery": (
                    recovered_integrity["actual_records"]
                ),
                "recovery_seconds": recovery_seconds,
                "recovery_throughput_records_per_second": round(
                    len(detected_missing)
                    / max(recovery_seconds, 0.000001),
                    4
                )
            },
            "baseline_version": baseline_version,
            "damaged_version": damaged_version,
            "recovered_version": recovered_version,
            "final_version": final_version,
            "repaired_replay_integrity": (
                repaired_replay_integrity
            ),
            "recovery_integrity": recovered_integrity,
            "repeated_recovery_integrity": repeated_integrity,
            "rollback_integrity": rollback_integrity,
            "original_delta_versions_before": original_versions,
            "original_delta_versions_after": final_versions,
            "incidents_total": len(resolved_incidents),
            "incidents_resolved": sum(
                incident["status"] == "RESOLVED"
                for incident in resolved_incidents
            ),
            "checks": checks,
            "checks_passed": sum(checks.values()),
            "total_checks": len(checks),
            "execution_seconds": round(
                time.perf_counter() - start, 3
            ),
            "status": (
                "PASS" if all(checks.values())
                else "FAIL"
            )
        }

        save_json(
            "phase07_recovery_report.json",
            report
        )

        save_json(
            "phase07_recovery_audit.json",
            results
        )

        save_json(
            "phase07_incident_lifecycle.json",
            resolved_incidents
        )

        save_json(
            "phase07_delta_history.json",
            history
        )

        save_json(
            "phase07_unresolved_records.json",
            unresolved
        )

        print(json.dumps(report, indent=4))

        if report["status"] != "PASS":
            raise RuntimeError(
                "Recovery verification failed."
            )

        print("SUCCESS: Self-healing pipeline verified.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
