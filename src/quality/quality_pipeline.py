import json
import time
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone

from src.quality.rule_engine import (
    load_config,
    detect_records
)
from src.quality.quality_scoring import calculate_quality
from src.quality.anomaly_detection import (
    fit_detector,
    score_records,
    evaluate_synthetic_anomalies,
    classification_metrics
)
from src.quality.incident_engine import create_incidents


OUTPUT = Path("outputs")


def save_json(name, data):
    path = OUTPUT / name

    path.write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        ),
        encoding="utf-8"
    )


def main():
    start = time.perf_counter()
    config = load_config()

    wrapped = [
        json.loads(line)
        for line in (
            OUTPUT / "phase06_bronze_events.jsonl"
        ).read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    records = [row["event"] for row in wrapped]

    detections = detect_records(records, config)

    for result, source in zip(detections, wrapped):
        result["kafka_partition"] = source["kafka_partition"]
        result["kafka_offset"] = source["kafka_offset"]

    quality = calculate_quality(
        records, detections, config
    )

    incidents = create_incidents(detections)

    clean = [
        event
        for event, result in zip(records, detections)
        if result["valid"]
    ]

    clean.sort(
        key=lambda event: (
            event["transaction_time"],
            event["event_id"]
        )
    )

    if len(clean) < 100:
        raise RuntimeError(
            "Insufficient valid records for ML evaluation."
        )

    fraction = config[
        "anomaly_detection"
    ]["training_fraction"]

    split = int(len(clean) * fraction)

    training = clean[:split]
    holdout = clean[split:]

    model, reference = fit_detector(training, config)

    anomaly_results = score_records(
        model, reference, holdout, config
    )

    anomaly_evaluation = evaluate_synthetic_anomalies(
        model, reference, holdout, config
    )

    # Ground truth is loaded only after rule detection.
    manifest = json.loads(
        (OUTPUT / "fault_injection_report.json").read_text(
            encoding="utf-8-sig"
        )
    )

    expected_faults = Counter(
        row["fault_type"]
        for row in manifest["fault_manifest"]
    )

    actual_faults = Counter(
        issue
        for result in detections
        for issue in result["issues"]
    )

    expected_invalid_ids = {
        row["injected_event_id"]
        for row in manifest["fault_manifest"]
        if row["fault_type"] != "DUPLICATE_EVENT"
    }

    labels = [
        int(event["event_id"] in expected_invalid_ids)
        for event in records
    ]

    predictions = [
        int(any(
            issue != "DUPLICATE_EVENT"
            for issue in result["issues"]
        ))
        for result in detections
    ]

    rule_evaluation = classification_metrics(
        labels, predictions
    )

    per_fault = {}

    for fault, expected_count in expected_faults.items():
        expected_ids = {
            row["injected_event_id"]
            for row in manifest["fault_manifest"]
            if row["fault_type"] == fault
        }

        matched = sum(
            fault in result["issues"]
            and result["event_id"] in expected_ids
            for result in detections
        )

        per_fault[fault] = {
            "expected": expected_count,
            "detected": actual_faults[fault],
            "matched": matched,
            "recall": round(
                matched / expected_count, 6
            )
        }

    checks = {
        "input_count_correct": len(records) == 10600,
        "clean_count_correct": len(clean) == 10000,
        "invalid_count_correct": (
            quality["invalid_records"] == 500
        ),
        "duplicate_count_correct": (
            quality["duplicate_records"] == 100
        ),
        "record_conservation": (
            quality["clean_records"]
            + quality["flagged_records"]
            == len(records)
        ),
        "all_injected_faults_matched": all(
            item["matched"] == item["expected"]
            and item["detected"] == item["expected"]
            for item in per_fault.values()
        ),
        "rule_precision_correct": (
            rule_evaluation["precision"] == 1.0
        ),
        "rule_recall_correct": (
            rule_evaluation["recall"] == 1.0
        ),
        "quality_score_in_range": (
            0 <= quality["quality_score"] <= 100
        ),
        "incidents_generated": len(incidents) > 0,
        "ml_holdout_evaluated": (
            len(anomaly_results) == len(holdout)
        ),
        "synthetic_benchmark_completed": (
            anomaly_evaluation[
                "injected_numeric_anomalies"
            ] > 0
        ),
        "training_holdout_disjoint": not (
            {event["event_id"] for event in training}
            & {event["event_id"] for event in holdout}
        )
    }

    report = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "engine_version": config["engine_version"],
        "quality": quality,
        "fault_detection": per_fault,
        "rule_evaluation": rule_evaluation,
        "machine_learning": {
            "algorithm": "IsolationForest",
            "training_records": len(training),
            "holdout_records": len(holdout),
            "holdout_ml_flags": sum(
                row["isolation_forest_anomaly"]
                for row in anomaly_results
            ),
            "holdout_statistical_flags": sum(
                row["statistical_anomaly"]
                for row in anomaly_results
            ),
            "evaluation": anomaly_evaluation
        },
        "incidents_generated": len(incidents),
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "total_checks": len(checks),
        "execution_seconds": round(
            time.perf_counter() - start, 3
        ),
        "status": (
            "PASS" if all(checks.values()) else "FAIL"
        )
    }

    save_json("phase06_quality_report.json", report)
    save_json("phase06_incidents.json", incidents)
    save_json("phase06_rule_detections.json", detections)
    save_json("phase06_anomaly_results.json", anomaly_results)

    print(json.dumps(report, indent=4))

    if report["status"] != "PASS":
        raise RuntimeError(
            "Phase 6 quality verification failed."
        )

    print("SUCCESS: Quality intelligence pipeline verified.")


if __name__ == "__main__":
    main()
