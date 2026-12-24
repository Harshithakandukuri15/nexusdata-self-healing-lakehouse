# NexusData Verified Project Results

Generated from actual local pipeline reports.

Generated: 2026-12-24T20:25:54.254913+00:00

## Data Quality and Recovery

| Metric | Measured result |
|---|---:|
| Input records | 10,600 |
| Repaired records | 500 |
| Duplicates suppressed | 100 |
| Unresolved records | 0 |
| Local quality score | 97.63 |
| Records before failure | 10,000 |
| Records after failure | 9,900 |
| Records after recovery | 10,000 |
| Recovery latency | 6.643 s |

## Performance Benchmarks

| Operation | Records | Median seconds | Records/s |
|---|---:|---:|---:|
| Business aggregation | 1,000 | 0.015221 | 65,697.41 |
| Business aggregation | 5,000 | 0.034700 | 144,093.88 |
| Business aggregation | 10,000 | 0.088246 | 113,319.46 |
| Data quality validation | 10,600 | 0.200570 | 52,849.46 |
| JSONL file loading | 10,000 | 0.140316 | 71,267.46 |

Methodology: One warm-up and five timed repetitions. Median wall-clock time reported.

These are local component benchmarks, not
distributed end-to-end throughput measurements.

## Databricks Workflow

Snapshot collected: 2026-12-24T20:03:16.350211+00:00

Overall result: SUCCESS

| Task | Result | Execution seconds |
|---|---|---:|
| Gold_Analytics_Verification | SUCCESS | 42.000 |
| Lakehouse_Processing | SUCCESS | 52.000 |
| Intelligent_Self_Healing | SUCCESS | 56.000 |

## Automated Verification

- Non-integration tests passed: 113
- Failures: 0
- Errors: 0
- Skipped: 0
- Eight dashboard pages passed smoke testing.

Integration tests are excluded from this final
non-integration test run.

## Environment

- Python: 3.11.9
- Operating system: Windows

## Evaluation Limitations

- Historical transaction replay.
- Synthetic anomaly evaluation.
- Controlled recovery in an isolated sandbox.
- Cloud status represents a collected snapshot.
- Benchmarks are machine-specific.
