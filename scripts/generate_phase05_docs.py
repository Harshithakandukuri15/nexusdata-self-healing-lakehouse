import json
import xml.etree.ElementTree as ET
from pathlib import Path


def load(name):
    return json.loads(
        (Path("outputs") / name).read_text(
            encoding="utf-8"
        )
    )


lake = load("delta_lakehouse_report.json")
features = load("delta_feature_report.json")

if lake["status"] != "PASS":
    raise RuntimeError("Lakehouse report failed")

if features["status"] != "PASS":
    raise RuntimeError("Feature report failed")

root = ET.parse(
    "outputs/phase05_test_results.xml"
).getroot()

suites = (
    [root]
    if root.tag == "testsuite"
    else root.findall("testsuite")
)

tests = sum(int(s.get("tests", 0)) for s in suites)
failures = sum(int(s.get("failures", 0)) for s in suites)
errors = sum(int(s.get("errors", 0)) for s in suites)
skipped = sum(int(s.get("skipped", 0)) for s in suites)

passed = tests - failures - errors - skipped

if failures or errors:
    raise RuntimeError("Automated tests failed")

content = f"""# Phase 5 - Delta Lake Medallion Architecture

## Objective

Transform the NexusData streaming output into a transactional
lakehouse with Bronze, Silver, Quarantine and Gold Delta tables.

## Technology Stack

- Python 3.11
- Apache Spark 4.0.1
- Delta Lake 4.0.0
- Apache Kafka
- Apache Parquet
- Spark SQL
- Pytest

## Architecture

```mermaid
flowchart TD
    A[Kafka Streaming Parquet] --> B[Bronze Delta]
    B --> C[Schema Validation]
    C --> D[Deduplication]
    C --> Q[Quarantine Delta]
    D --> Q
    D --> E[Silver Delta]
    E --> F[Gold Analytics]
    E --> G[Incremental MERGE Verification]
    F --> H[Integrity Verification]
    Q --> H
```

## Verified Lakehouse Results

| Metric | Result |
|---|---:|
| Bronze records | {lake['bronze_records']} |
| Silver records | {lake['silver_records']} |
| Quarantined records | {lake['quarantine_records']} |
| Invalid records | {lake['invalid_records']} |
| Duplicate records | {lake['duplicate_records']} |
| Missing payloads | {lake['missing_payloads']} |
| Unexpected payloads | {lake['unexpected_payloads']} |
| Gold tables | {len(lake['gold_tables'])} |
| Pipeline execution seconds | {lake['execution_seconds']} |
| Automated tests passed | {passed}/{tests} |

## Delta Lake Feature Verification

"""

for name, passed_check in features["checks"].items():
    content += (
        f"- {name}: "
        f"{'PASS' if passed_check else 'FAIL'}\n"
    )

content += "\n## Gold Analytics Tables\n\n"

for name, details in lake["gold_tables"].items():
    content += f"- {name}: {details['rows']} rows\n"

content += """

## Engineering Guarantees Demonstrated

- Transactional Delta table writes and updates.
- Preservation of source payloads and Kafka coordinates.
- Validation and deterministic duplicate routing.
- Controlled insert-only MERGE replay without additional records.
- Historical version access using Delta time travel.
- Rejection of an incompatible schema.
- Record conservation across Silver and Quarantine.

## Limitations

- Local single-machine execution.
- Historical replay rather than live commercial traffic.
- Bronze is currently loaded from Phase 4 streaming Parquet.
- Main lakehouse construction uses full snapshot overwrites.
- Incremental MERGE is verified separately, not yet an
  end-to-end continuous incremental ingestion pipeline.
- Multi-table writes are not one atomic transaction.
- No concurrent writer or comprehensive crash-recovery tests.
- Automated integration assertions use generated local reports.

## Next Phase

Implement comprehensive data quality rules, anomaly detection,
quality scoring, incident reporting and monitoring.
"""

Path(
    "docs/phase_05_delta_lakehouse.md"
).write_text(content, encoding="utf-8")

print("SUCCESS: Phase 5 documentation generated.")
