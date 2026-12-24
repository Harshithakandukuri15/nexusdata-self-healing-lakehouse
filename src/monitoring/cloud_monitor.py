import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]

JOB_NAME = "NexusData-Cloud-Automated-Pipeline"


def run_cli(arguments, profile="NEXUSDATA"):
    command = [
        "databricks",
        *arguments,
        "--profile", profile,
        "--output", "json",
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=True,
    )

    return json.loads(result.stdout)


def normalize_items(response, key):
    if isinstance(response, list):
        return response

    if isinstance(response, dict):
        return response.get(key, [])

    raise ValueError("Unexpected Databricks response")


def collect_cloud_status(profile="NEXUSDATA"):
    jobs = normalize_items(
        run_cli(
            ["jobs", "list", "--name", JOB_NAME],
            profile,
        ),
        "jobs",
    )

    matched = [
        job for job in jobs
        if job.get("settings", {}).get("name") == JOB_NAME
    ]

    if len(matched) != 1:
        raise RuntimeError(
            "Expected exactly one NexusData cloud job"
        )

    job_id = matched[0]["job_id"]

    runs = normalize_items(
        run_cli([
            "jobs", "list-runs",
            "--job-id", str(job_id),
            "--limit", "10",
        ], profile),
        "runs",
    )

    if not runs:
        raise RuntimeError("No cloud job runs found")

    runs.sort(
        key=lambda item: item.get("start_time", 0),
        reverse=True,
    )

    latest = run_cli(
        ["jobs", "get-run", str(runs[0]["run_id"])],
        profile,
    )

    tasks = []

    for task in latest.get("tasks", []):
        state = task.get("state", {})

        tasks.append({
            "task": task.get("task_key"),
            "lifecycle": state.get("life_cycle_state"),
            "result": state.get("result_state"),
            "execution_seconds": (
                task.get("execution_duration", 0) / 1000
            ),
            "setup_seconds": (
                task.get("setup_duration", 0) / 1000
            ),
        })

    history = []

    for run in runs:
        state = run.get("state", {})

        history.append({
            "started_at": datetime.fromtimestamp(
                run.get("start_time", 0) / 1000,
                timezone.utc,
            ).isoformat(),
            "result": state.get("result_state"),
            "lifecycle": state.get("life_cycle_state"),
            "duration_seconds": (
                run.get("run_duration", 0) / 1000
            ),
        })

    report = {
        "collected_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "job_name": JOB_NAME,
        "result": latest.get("state", {}).get(
            "result_state"
        ),
        "lifecycle": latest.get("state", {}).get(
            "life_cycle_state"
        ),
        "tasks": tasks,
        "history": history,
    }

    destination = (
        ROOT / "outputs/monitoring/cloud_status.json"
    )

    destination.parent.mkdir(
        parents=True, exist_ok=True
    )

    destination.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    return report


if __name__ == "__main__":
    try:
        report = collect_cloud_status()

        print(json.dumps(report, indent=2))
        print("SUCCESS: Cloud monitoring snapshot collected")

    except Exception as error:
        print(
            "Cloud monitoring unavailable:",
            type(error).__name__,
        )
        raise SystemExit(1)
