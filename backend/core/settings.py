from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUTS_DIR = PROJECT_ROOT / "outputs"

DATA_DIR = PROJECT_ROOT / "data"

API_VERSION = "2.0.0"

API_PREFIX = "/api/v1"

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

REPORTS = {
    "lakehouse": (
        "delta_lakehouse_report.json",
    ),
    "quality": (
        "phase06_quality_report.json",
    ),
    "anomalies": (
        "phase06_anomaly_results.json",
    ),
    "incidents": (
        "phase06_incidents.json",
    ),
    "recovery": (
        "phase07_recovery_report.json",
    ),
    "recovery_audit": (
        "phase07_recovery_audit.json",
    ),
    "streaming": (
        "streaming_recovery_report.json",
    ),
    "cloud": (
        "phase09_cloud_report.json",
        "phase09_cloud_status.json",
        "cloud_monitoring_report.json",
        "cloud_operations_report.json",
        "cloud_status_report.json",
        "cloud_status.json",
    ),
    "performance": (
        "phase09_benchmark_report.json",
        "phase09_performance_report.json",
        "performance_benchmark_report.json",
        "benchmark_report.json",
        "performance_benchmarks.json",
    ),
}

REPORTS["cloud"] = (
    "monitoring/cloud_status.json",
    *REPORTS["cloud"],
)

REPORTS["performance"] = (
    "benchmarks/phase09_benchmark.json",
    *REPORTS["performance"],
)
