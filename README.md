# NexusData

## Self-Healing Cloud Lakehouse and Real-Time Data Intelligence Platform

NexusData is an advanced Data Engineering and Artificial Intelligence
portfolio project focused on building reliable, scalable and observable
data infrastructure.

## Project Status

Under active development.

## Problem Statement

Modern data pipelines face challenges such as duplicate records,
schema changes, corrupted data, processing failures and data loss.

NexusData aims to detect these issues, isolate invalid records,
and perform controlled pipeline recovery.

## Project Objectives

- Build batch and real-time data ingestion pipelines.
- Implement distributed data processing.
- Develop Bronze, Silver and Gold data layers.
- Automate data quality validation.
- Detect data anomalies and pipeline failures.
- Implement controlled recovery and event replay.
- Measure system reliability and performance.
- Deploy and monitor the platform.

## Planned Technology Stack

- Python
- SQL
- Apache Kafka
- Apache Spark
- Delta Lake
- Databricks
- PostgreSQL
- Apache Airflow
- dbt
- Docker
- Terraform
- GitHub Actions
- Streamlit

## Development Roadmap

- [x] Environment verification
- [x] Project structure
- [ ] Data generation and ingestion
- [ ] Distributed processing
- [ ] Lakehouse implementation
- [ ] Data quality and anomaly detection
- [ ] Self-healing and recovery
- [ ] Cloud deployment
- [ ] Monitoring and benchmarking
- [ ] Final documentation

## Results

Results and performance benchmarks will be published as development progresses.

## Academic Context

Personal engineering portfolio project developed as part of my
learning journey in Data Engineering and Artificial Intelligence
at ESILV Paris, France.

## Implementation Progress

| Phase | Status |
|---|---|
| Phase 1 - Project setup | Completed |
| Phase 2 - Dataset engineering | Completed |
| Phase 3 - Batch and real-time ingestion | Upcoming |
| Phase 4 - Distributed processing | Planned |
| Phase 5 - Lakehouse architecture | Planned |
| Phase 6 - Data quality and anomaly detection | Planned |
| Phase 7 - Self-healing and recovery | Planned |
| Phase 8 - Cloud deployment | Planned |
| Phase 9 - Monitoring and benchmarking | Planned |
| Phase 10 - Final demonstration | Planned |

## Verified Engineering Results

| Metric | Result |
|---|---:|
| Historical records profiled | 1,067,371 |
| Unique invoices | 53,628 |
| Unique product codes | 5,305 |
| Unique customers | 5,942 |
| Countries represented | 43 |
| Structured events generated | 10,000 |
| Controlled faulty events | 600 |
| Fault categories | 6 |
| Automated tests passed | 20/20 |
| Test execution time | 2.59 seconds |

## Current Architecture

```mermaid
flowchart TD
    A[UCI Online Retail II Dataset] --> B[Dataset Inspection]
    B --> C[Full Dataset Profiling]
    C --> D[Transaction Event Generator]
    S[Transaction Schema v1.0.0] --> D
    D --> E[Original JSONL Events]
    E --> F[Controlled Fault Injection]
    F --> G[Fault-Injected JSONL Events]
    F --> H[Fault Manifest]
    E --> I[Automated Testing]
    G --> I
    H --> I
    I --> J[Apache Kafka - Planned]


```

## Technical Documentation

[Phase 2 - Dataset Engineering](docs/phase_02_dataset_engineering.md)

## Testing

Run unit tests:

    python -m pytest -m "not integration" -v

Run all tests after generating the required local datasets:

    python -m pytest -v


## Phase 3 - Real-Time Kafka Ingestion

Status: Implemented and benchmarked locally.

NexusData now includes a containerized Apache Kafka
environment, Python producers and consumers, delivery
tracking, partition monitoring and automated data
reconciliation.

### Verified Engineering Results

| Metric | Result |
|---|---:|
| Dataset records profiled | 1,067,371 |
| Transaction events generated | 10,000 |
| Controlled faulty events | 600 |
| Kafka events delivered | 10,600 |
| Producer throughput | 2,029.68 events/sec |
| Delivery success rate | 100% |
| Payload integrity | 100% |
| Missing Kafka offsets | 0 |
| Integrity checks | 10/10 passed |
| CI-compatible tests | 27 passed |

### Technical Documentation

[Phase 3 - Kafka Ingestion](docs/phase_03_kafka_ingestion.md)

### Upcoming Development

- PySpark distributed data processing
- Bronze, Silver and Gold lakehouse architecture
- Automated data quality and anomaly detection
- Self-healing and controlled failure recovery
- Cloud deployment and monitoring


## Phase 4 - PySpark Processing

The distributed processing layer implements:

- Explicit transaction schemas and safe type conversion
- Distributed data profiling
- Invalid record detection and deduplication
- Seven Spark SQL business analytics queries
- Four local Spark benchmark configurations
- Direct Kafka Structured Streaming
- Parquet persistence and checkpoint restart verification

See the [Phase 4 technical documentation](docs/phase_04_spark_processing.md)
for measured results, architecture and engineering limitations.


## Phase 5 - Delta Lakehouse

The transactional lakehouse includes:

- Bronze Delta tables preserving raw events and Kafka lineage
- Silver Delta tables with validated and deduplicated events
- Quarantine Delta tables for rejected and duplicate records
- Seven Gold business analytics tables
- Delta transaction logs and time travel
- Schema enforcement and incremental MERGE verification
- End-to-end record conservation and payload reconciliation

See the [Phase 5 technical documentation](docs/phase_05_delta_lakehouse.md)
for measured results, architecture and engineering limitations.


## Phase 6 - Intelligent Data Quality

The quality intelligence layer implements:

- Configurable data quality validation rules
- Required-field and schema conformity checks
- Deterministic duplicate detection
- Weighted data quality scoring
- Statistical anomaly detection using modified Z-scores
- Isolation Forest machine learning
- Chronological training and holdout evaluation
- Synthetic anomaly benchmarking
- Evidence-based incident generation
- Recommended recovery actions
- Automated regression testing

See the [Phase 6 technical documentation](docs/phase_06_quality_intelligence.md)
for measured results, architecture and limitations.


## Phase 7 - Self-Healing and Automated Recovery

The recovery engine implements:

- Configurable recovery policies
- Trusted-source data restoration
- Canonical transaction identity recovery
- Exact duplicate suppression
- Safe handling of unresolved faults
- Transactional Delta MERGE replay
- Controlled missing-record failure simulation
- Idempotent recovery verification
- Historical version access and rollback
- Incident lifecycle management
- Recovery auditing and performance benchmarking
- Automated regression testing

Recovery is demonstrated in an isolated Delta sandbox,
without modifying the original lakehouse tables.

See the [Phase 7 technical documentation](docs/phase_07_self_healing.md)
for measured results, architecture and limitations.


## Phase 8 - Cloud Deployment and Automation

NexusData is deployed to Databricks serverless compute
using Unity Catalog, PySpark and Delta Lake.

| Cloud Metric | Verified Interactive Result |
|---|---:|
| Processed records | 10,600 |
| Clean transactions | 10,000 |
| Quarantined records | 600 |
| Integrity checks | 13/13 |
| Cloud quality score | 97.17% |
| Synthetic anomaly recall | 100% |
| Corrupted records repaired | 500 |
| Duplicate events suppressed | 100 |
| Unresolved events | 0 |
| Controlled recovery time | 3.55 seconds |
| Recovery throughput | 28.19 records/sec |

The three-task automated Databricks workflow has
completed successfully.

Deployment configuration and exported cloud notebooks
are available under `infrastructure/databricks/`.

See [Phase 8 Documentation](docs/phase_08_cloud_deployment.md)
for architecture, deployment instructions, evaluation
results and implementation limitations.

## Phase 9 - Monitoring Dashboard and Performance Benchmarking

NexusData includes an interactive Streamlit control center
with eight monitoring and analytics pages.

Features include business KPIs, data quality analysis,
ML anomaly evaluation, controlled recovery visualization,
Databricks workflow monitoring and measured component
performance benchmarks.

Run locally:

```powershell
python -m streamlit run dashboard/app.py
```

See [Phase 9 Documentation](docs/phase_09_monitoring_dashboard.md)
for implementation details and limitations.
