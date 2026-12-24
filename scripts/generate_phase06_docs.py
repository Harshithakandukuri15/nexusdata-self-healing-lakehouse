import json
from pathlib import Path
import xml.etree.ElementTree as ET

report = json.loads(
    Path(
        "outputs/phase06_quality_report.json"
    ).read_text(encoding="utf-8")
)

quality = report["quality"]
ml = report["machine_learning"]
evaluation = ml["evaluation"]
rules = report["rule_evaluation"]

root = ET.parse(
    "outputs/phase06_test_results.xml"
).getroot()

suites = (
    [root]
    if root.tag == "testsuite"
    else root.findall("testsuite")
)

tests = sum(
    int(suite.get("tests", 0))
    for suite in suites
)

failures = sum(
    int(suite.get("failures", 0))
    + int(suite.get("errors", 0))
    for suite in suites
)

skipped = sum(
    int(suite.get("skipped", 0))
    for suite in suites
)

if report["status"] != "PASS" or failures:
    raise RuntimeError("Verification failed.")

content = f"""# Phase 6 - Intelligent Data Quality

## Objective

Introduce automated rule-based data validation,
quality scoring, machine learning anomaly detection
and incident generation into NexusData.

## Architecture

```mermaid
flowchart TD
    A[Bronze Delta] --> B[Payload Reconciliation]
    B --> C[Configurable Rule Engine]
    C --> D[Quality Scoring]
    C --> E[Incident Generation]
    C --> F[Validated Records]
    F --> G[Chronological Train Holdout Split]
    G --> H[Isolation Forest]
    G --> I[Statistical Anomaly Detection]
    H --> J[Evaluation]
    I --> J
    D --> K[Quality Report]
    E --> K
    J --> K
```

## Verified Results

| Metric | Result |
|---|---:|
| Input records | {quality['total_records']} |
| Clean records | {quality['clean_records']} |
| Flagged records | {quality['flagged_records']} |
| Invalid records | {quality['invalid_records']} |
| Duplicate records | {quality['duplicate_records']} |
| Weighted quality score | {quality['quality_score']} |
| Quality status | {quality['quality_status']} |
| Rule precision | {rules['precision']} |
| Rule recall | {rules['recall']} |
| Rule F1-score | {rules['f1_score']} |
| ML training records | {ml['training_records']} |
| ML holdout records | {ml['holdout_records']} |
| Synthetic numeric anomalies | {evaluation['injected_numeric_anomalies']} |
| Incident categories | {report['incidents_generated']} |
| Automated tests passed | {tests - failures - skipped}/{tests} |

## Fault Detection

| Fault | Expected | Matched |
|---|---:|---:|
"""

for name, details in report["fault_detection"].items():
    content += (
        f"| {name} | {details['expected']} "
        f"| {details['matched']} |\n"
    )

content += "\n## Synthetic Anomaly Benchmark\n\n"
content += "| Detector | Precision | Recall | F1 |\n"
content += "|---|---:|---:|---:|\n"

for name in (
    "isolation_forest",
    "statistical_detector"
):
    metrics = evaluation[name]

    content += (
        f"| {name} | {metrics['precision']} "
        f"| {metrics['recall']} "
        f"| {metrics['f1_score']} |\n"
    )

content += """

## Engineering Decisions

- Detection rules do not consume fault-manifest labels.
- Ground truth is used after detection for evaluation.
- Missing optional customer identifiers are permitted.
- Negative quantities can represent legitimate returns.
- Original Bronze Delta records remain unchanged.
- Incidents contain observed conditions and suggested actions.
- Root causes are hypotheses requiring verification.
- Quality weights and thresholds are configurable.

## Limitations

- Local execution and historical transaction replay.
- Quality extraction collects the small benchmark into memory.
- Fault evaluation is specific to the controlled injected faults.
- Unmodified holdout records are assumed normal.
- Synthetic numeric anomalies are not real fraud labels.
- Anomaly flags do not automatically prove corruption.
- Quality weights are engineering defaults, not business SLAs.
- Incident reports are local JSON files, not a live alert service.
- Automatic recovery is not executed in this phase.

## Next Phase

Implement controlled recovery, repair policies,
idempotent replay, incident lifecycle management
and post-recovery integrity verification.
"""

Path(
    "docs/phase_06_quality_intelligence.md"
).write_text(content, encoding="utf-8")

print("SUCCESS: Phase 6 documentation generated.")
print(f"Tests passed: {tests - failures - skipped}/{tests}")
