# Phase 6 - Intelligent Data Quality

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
| Input records | 10600 |
| Clean records | 10000 |
| Flagged records | 600 |
| Invalid records | 500 |
| Duplicate records | 100 |
| Weighted quality score | 97.627 |
| Quality status | WARNING |
| Rule precision | 1.0 |
| Rule recall | 1.0 |
| Rule F1-score | 1.0 |
| ML training records | 7000 |
| ML holdout records | 3000 |
| Synthetic numeric anomalies | 100 |
| Incident categories | 6 |
| Automated tests passed | 98/98 |

## Fault Detection

| Fault | Expected | Matched |
|---|---:|---:|
| DUPLICATE_EVENT | 100 | 100 |
| MISSING_INVOICE_ID | 100 | 100 |
| INVALID_QUANTITY | 100 | 100 |
| INVALID_PRICE | 100 | 100 |
| INVALID_TIMESTAMP | 100 | 100 |
| SCHEMA_MISMATCH | 100 | 100 |

## Synthetic Anomaly Benchmark

| Detector | Precision | Recall | F1 |
|---|---:|---:|---:|
| isolation_forest | 0.606061 | 1.0 | 0.754717 |
| statistical_detector | 0.694444 | 1.0 | 0.819672 |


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
