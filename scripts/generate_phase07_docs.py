import json
from pathlib import Path
import xml.etree.ElementTree as ET


report = json.loads(
    Path(
        "outputs/phase07_recovery_report.json"
    ).read_text(encoding="utf-8")
)

simulation = report["failure_simulation"]

root = ET.parse(
    "outputs/phase07_test_results.xml"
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

if report["status"] != "PASS" or failures or skipped:
    raise RuntimeError("Verification failed.")

content = f"""# Phase 7 - Self-Healing and Automated Recovery

## Objective

Implement policy-controlled recovery, trusted-source
repair, duplicate suppression, transactional replay,
failure simulation and post-recovery verification.

## Architecture

```mermaid
flowchart TD
    A[Phase 6 Incidents] --> B[Recovery Policy Engine]
    C[Trusted Source Index] --> B
    B --> D[Verified Repair]
    B --> E[Duplicate Suppression]
    B --> F[Unresolved Quarantine]
    D --> G[Delta Recovery Sandbox]
    E --> H[Recovery Audit]
    G --> I[Failure Simulation]
    I --> J[Missing Record Detection]
    J --> K[Idempotent MERGE]
    K --> L[Integrity Verification]
    L --> M[Rollback Verification]
    M --> N[Incident Lifecycle]
    N --> H
```

## Verified Recovery Results

| Metric | Result |
|---|---:|
| Input records | {report['input_records']} |
| Trusted original records | {report['trusted_records']} |
| Corrupted records repaired | {report['repaired_records']} |
| Duplicates suppressed | {report['duplicates_suppressed']} |
| Unresolved records | {report['unresolved_records']} |
| Recovery decision success rate | {report['recovery_decision_success_rate']}% |
| Decision execution seconds | {report['decision_execution_seconds']} |
| Incidents resolved in sandbox | {report['incidents_resolved']} |
| Verification checks | {report['checks_passed']}/{report['total_checks']} |
| Automated tests passed | {tests}/{tests} |

## Controlled Failure Simulation

| Metric | Result |
|---|---:|
| Records before failure | {simulation['records_before_failure']} |
| Records deliberately removed | {simulation['records_removed']} |
| Records after failure | {simulation['records_after_failure']} |
| Missing records detected | {simulation['records_detected_missing']} |
| Records after recovery | {simulation['records_after_recovery']} |
| Recovery execution seconds | {simulation['recovery_seconds']} |
| Recovery records per second | {simulation['recovery_throughput_records_per_second']} |

## Verification Checks

"""

for name, passed in report["checks"].items():
    content += (
        f"- {name}: "
        f"{'PASS' if passed else 'FAIL'}\n"
    )

content += """

## Engineering Guarantees Demonstrated

- Trusted-source lookup using stable source lineage.
- Restoration of supported corrupted fields.
- Verification of unchanged fields before repair.
- Restoration of canonical event identity.
- Rejection of unknown or ambiguous recovery cases.
- Suppression of exact duplicate payloads.
- Insert-only Delta MERGE replay.
- Detection and restoration of deliberately missing records.
- Repeated recovery without duplicate insertion.
- Historical version access and transactional rollback.
- Preservation of existing Bronze, Silver and Quarantine versions.
- Incident resolution gated by recovery verification.
- Recovery audit with Kafka coordinates and payload hashes.

## Limitations

- Recovery runs locally in an isolated Delta sandbox.
- The trusted source is an available historical dataset copy.
- The fault manifest is used for evaluation, not repair.
- The recovery table stores canonical payloads and identifiers,
  not the full production Silver analytical schema.
- The benchmark uses known injected corruption types.
- Recovery is triggered manually, not by an always-on service.
- ML anomaly flags do not authorize automatic data repair.
- The controlled deletion scenario is not a real infrastructure outage.
- Replay conflict checking assumes a single writer.
- Recovery timing is local and is not a production SLA.
- No production tables are repaired or overwritten.
- Report-based integration tests require generated local artifacts.

## Next Phase

Deploy the pipeline and recovery components to a cloud
environment with orchestration, secure configuration,
scheduled execution and operational monitoring.
"""

Path(
    "docs/phase_07_self_healing.md"
).write_text(content, encoding="utf-8")

print("SUCCESS: Phase 7 documentation generated.")
print(f"Tests passed: {tests}/{tests}")
