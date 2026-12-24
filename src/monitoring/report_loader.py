import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]

REPORTS = {
    "lakehouse": "delta_lakehouse_report.json",
    "quality": "phase06_quality_report.json",
    "recovery": "phase07_recovery_report.json",
    "incidents": "phase06_incidents.json",
    "anomalies": "phase06_anomaly_results.json",
    "recovery_audit": "phase07_recovery_audit.json",
    "streaming": "streaming_recovery_report.json",
    "cloud": "monitoring/cloud_status.json",
    "benchmark": "benchmarks/phase09_benchmark.json",
}


def read_json(path):
    path = Path(path)
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def load_report(name, root=None):
    if name not in REPORTS:
        raise ValueError(f"Unknown report: {name}")

    root = Path(root) if root is not None else ROOT
    path = root / "outputs" / REPORTS[name]

    if not path.is_file():
        return None

    return read_json(path)


def load_all_reports(root=None):
    return {
        name: load_report(name, root)
        for name in REPORTS
    }


def report_metadata(name, root=None):
    root = Path(root) if root is not None else ROOT
    path = root / "outputs" / REPORTS[name]

    if not path.exists():
        return {"available": False}

    return {
        "available": True,
        "size_bytes": path.stat().st_size,
        "modified_at": datetime.fromtimestamp(
            path.stat().st_mtime, timezone.utc
        ).isoformat(),
    }


def read_transactions(root=None):
    root = Path(root) if root is not None else ROOT
    path = root / "data/raw/transaction_events.jsonl"

    if not path.is_file():
        raise FileNotFoundError(path)

    with path.open(encoding="utf-8-sig") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]
