# Phase 8 - Cloud Deployment and Automation

## Overview

NexusData extends its local Kafka, PySpark and Delta Lake
architecture into a Databricks serverless cloud environment.

## Technology Stack

- Databricks Free Edition
- Serverless PySpark 4.2.0
- Delta Lake
- Unity Catalog
- Spark SQL
- Scikit-learn
- NumPy
- Databricks CLI
- Databricks Asset Bundles
- YAML Infrastructure as Code

## Cloud Architecture

Local transaction generation and Kafka processing
    -> JSONL file upload
    -> Databricks managed volumes
    -> Bronze Delta Lake
    -> Silver and Quarantine
    -> Gold analytics
    -> Data quality and anomaly detection
    -> Controlled self-healing
    -> Monitoring and recovery tables

## Cloud Infrastructure

- Seven project schemas
- Two managed volumes
- Seventeen project Delta tables
- Three dependent automated notebook tasks

## Verified Interactive Cloud Results

| Metric | Result |
|---|---:|
| Input records | 10,600 |
| Silver records | 10,000 |
| Quarantine records | 600 |
| Invalid transactions | 500 |
| Duplicate transactions | 100 |
| Gold tables | 7 |
| Integrity checks | 13/13 |
| Missing payloads | 0 |
| Unexpected payloads | 0 |
| Cloud quality score | 97.17% |
| Incident categories | 6 |

The cloud quality score equally weights validity and
uniqueness, unlike the local four-component score.

## Machine Learning Evaluation

- Training records: 7,000
- Holdout records: 3,000
- Synthetic anomalies: 100

| Algorithm | Precision | Recall | F1 |
|---|---:|---:|---:|
| Isolation Forest | 60.61% | 100% | 75.47% |
| Modified Z-score | 69.44% | 100% | 81.97% |

Both algorithms detected all injected synthetic anomalies.
The holdout records are assumed normal rather than
independently labelled.

## Self-Healing Results

| Metric | Result |
|---|---:|
| Corrupted records repaired | 500 |
| Duplicates suppressed | 100 |
| Unresolved records | 0 |
| Records before failure | 10,000 |
| Records after failure | 9,900 |
| Records after recovery | 10,000 |
| Recovery latency | 3.547 seconds |
| Recovery throughput | 28.19 records/second |
| Total notebook execution | 52.39 seconds |
| Protected tables unchanged | True |

These measurements were obtained during the interactive
cloud notebook execution on December 24, 2026.

Recovery was performed in an isolated Delta sandbox using
trusted-source reconciliation and insert-only Delta MERGE.

## Automated Databricks Workflow

| Task | Verified Status |
|---|---|
| Lakehouse_Processing | SUCCESS |
| Gold_Analytics_Verification | SUCCESS |
| Intelligent_Self_Healing | SUCCESS |

The overall automated job and all three dependent tasks
were verified through the Databricks Jobs API.

## Deployment Instructions

1. Install the Databricks CLI.
2. Authenticate with the target workspace using OAuth.
3. Import the four exported Python notebooks.
4. Execute the cloud setup notebook.
5. Upload the required source and configuration files.
6. Set the notebook directory variable.
7. Validate and deploy the bundle.
8. Execute the automated workflow.

Authenticate:

```powershell
databricks auth login --host YOUR_WORKSPACE_URL --profile NEXUSDATA
```

Configure and deploy:

```powershell
$env:BUNDLE_VAR_notebook_root = "YOUR_NOTEBOOK_DIRECTORY"

cd infrastructure/databricks

databricks bundle validate -t dev --profile NEXUSDATA
databricks bundle deploy -t dev --profile NEXUSDATA
databricks bundle run -t dev nexusdata_pipeline --profile NEXUSDATA
```

The workspace host is resolved from the authenticated CLI
profile rather than a bundle host variable.

## Security

- OAuth authentication
- Parameterized notebook directory
- Deployment state excluded from Git
- Isolated recovery sandbox
- Protected source and analytical tables

## Limitations

- Historical transaction replay, not live business traffic.
- Local Kafka and cloud Databricks are not continuously connected.
- ML evaluation uses synthetic anomalies.
- ML processing uses a small driver-side dataset.
- Recovery assumes a correct trusted source.
- Recovery is demonstrated in an isolated sandbox.
- ML anomaly flags do not trigger automatic repairs.
- No recurring workflow schedule is enabled.
- Multi-table snapshot replacement is not atomic.
- Databricks Free Edition resource limits apply.
