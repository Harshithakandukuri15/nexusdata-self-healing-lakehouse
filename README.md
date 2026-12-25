# NexusData

### Self-Healing Cloud Lakehouse & Intelligent Data Reliability Platform

![Version](https://img.shields.io/badge/version-2.0.0-blue)
![Tests](https://img.shields.io/badge/tests-143%20passed-brightgreen)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Spark](https://img.shields.io/badge/Apache-Spark-orange)
![Delta Lake](https://img.shields.io/badge/Delta-Lake-blue)
![Databricks](https://img.shields.io/badge/Cloud-Databricks-red)
![React](https://img.shields.io/badge/React-19-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Vercel](https://img.shields.io/badge/Demo-Vercel-black)

**Ingest. Detect. Isolate. Recover. Deliver trusted data.**

## Live Public Demonstration

### [Launch NexusData Intelligence Platform](https://nexusdata-intelligence.vercel.app)

Explore eight interactive dashboard modules presenting
historical engineering results, business analytics,
data quality, anomaly detection and controlled recovery.

The public demonstration uses sanitized historical
snapshots. It does not execute live cloud jobs.

![NexusData Overview](docs/screenshots/v2-public/01-overview.png)

## Project Overview

NexusData is an experimental data reliability platform
combining distributed processing, transactional lakehouse
storage, intelligent anomaly detection, automated data
validation and controlled self-healing.

The project demonstrates how data pipelines can detect,
isolate and recover from supported data failures while
preserving trusted analytical datasets.

## Engineering Results

| Metric | Verified result |
|---|---:|
| Historical events processed | 10,600 |
| Trusted transactions | 10,000 |
| Injected faulty or duplicate events | 600 |
| Detected incident groups | 6 |
| Supported repairs | 500 |
| Duplicate suppressions | 100 |
| Unresolved recovery records | 0 |
| Gold analytics tables | 7 |
| Cloud workflow execution | SUCCESS |
| Recorded cloud execution duration | 158.6 seconds |
| Pipeline regression tests | 113 |
| FastAPI tests | 18 |
| Playwright browser tests | 12 |
| Total tests passed | 143 |

Results originate from controlled project experiments.
The final regression suite excluded 34 external
integration tests.

## System Architecture

```mermaid
flowchart TD
    A[Historical Retail Dataset] --> B[Event Generation]
    B --> C[Apache Kafka]
    C --> D[PySpark Structured Streaming]
    D --> E[Bronze Delta Lake]
    E --> F[Data Quality Validation]
    F --> G[Silver Delta Lake]
    F --> H[Quarantine]
    H --> I[Controlled Recovery Sandbox]
    G --> J[Gold Analytics]
    B --> K[Historical Cloud File Upload]
    K --> L[Databricks Serverless Pipeline]
    L --> M[Cloud Execution Evidence]
    J --> N[Local Reports]
    I --> N
    M --> N
    N --> O[FastAPI Backend]
    O --> P[React Dashboard]
    O --> Q[Sanitized Historical Snapshots]
    Q --> R[Vercel Public Demonstration]
```

## Dashboard Showcase

### 1. Operations Overview

Platform metrics and engineering results.

![Overview](docs/screenshots/v2-public/01-overview.png)

### 2. Business Intelligence

Historical revenue, transaction and product analytics.

![Business](docs/screenshots/v2-public/02-business.png)

### 3. Data Quality

Validation results and anonymized incident evidence.

![Quality](docs/screenshots/v2-public/03-quality.png)

### 4. AI Intelligence

Isolation Forest and robust statistical anomaly analysis.

![AI](docs/screenshots/v2-public/04-ai-intelligence.png)

### 5. Self-Healing

Historical recovery replay and selected audit evidence.

![Recovery](docs/screenshots/v2-public/05-self-healing.png)

### 6. Cloud Operations

Stored Databricks workflow execution results.

![Cloud](docs/screenshots/v2-public/06-cloud.png)

### 7. Performance Lab

Local component benchmarks and throughput measurements.

![Performance](docs/screenshots/v2-public/07-performance.png)

### 8. System Reports

Inspectable sanitized engineering reports.

![Reports](docs/screenshots/v2-public/08-system-reports.png)

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python, SQL, TypeScript |
| Streaming | Apache Kafka |
| Distributed processing | PySpark |
| Transactional storage | Delta Lake |
| Cloud computing | Databricks Serverless |
| Machine learning | Scikit-learn |
| Backend | FastAPI |
| Frontend | React, Vite, Recharts |
| Containers | Docker |
| Testing | Pytest, Playwright |
| CI | GitHub Actions |
| Public demonstration | Vercel |

## Repository Structure

```text
nexusdata-self-healing-lakehouse/
    backend/
    frontend/
    config/
    dashboard/
    data/
    docs/
    infrastructure/
    scripts/
    src/
    tests/
    outputs/
    .github/workflows/
    requirements.txt
    README.md
```

Generated datasets and original execution reports
are excluded from Git.

## Run Locally

Complete the environment setup and generate the
required data and reports before starting the application.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd frontend
npm.cmd ci
cd ..
.\scripts\start_nexusdata_v2.ps1
```

- Local dashboard: http://127.0.0.1:5173
- FastAPI documentation: http://127.0.0.1:8000/docs

## Technical Documentation

- [Architecture](docs/architecture.md)
- [Demo Guide](docs/demo_guide.md)
- [Development History](docs/development_history.md)
- [Final Results](docs/final_results.md)
- [Installation And Execution](docs/installation_and_execution.md)
- [Phase 02 Dataset Engineering](docs/phase_02_dataset_engineering.md)
- [Phase 03 Kafka Ingestion](docs/phase_03_kafka_ingestion.md)
- [Phase 04 Spark Processing](docs/phase_04_spark_processing.md)
- [Phase 05 Delta Lakehouse](docs/phase_05_delta_lakehouse.md)
- [Phase 06 Quality Intelligence](docs/phase_06_quality_intelligence.md)
- [Phase 07 Self Healing](docs/phase_07_self_healing.md)
- [Phase 08 Cloud Deployment](docs/phase_08_cloud_deployment.md)
- [Phase 09 Monitoring Dashboard](docs/phase_09_monitoring_dashboard.md)
- [Phase 11 Fastapi Backend](docs/phase_11_fastapi_backend.md)
- [Phase 12 React Frontend](docs/phase_12_react_frontend.md)
- [Phase 13 Dashboard Modules](docs/phase_13_dashboard_modules.md)
- [Phase 14 Integration Testing](docs/phase_14_integration_testing.md)
- [Release V2](docs/release_v2.md)
- [Technology Stack](docs/technology_stack.md)

- [Public Demonstration](docs/public_demo.md)

## Releases

- [v2.0.0 - Intelligence Platform](https://github.com/Harshithakandukuri15/nexusdata-self-healing-lakehouse/releases/tag/v2.0.0)
- [v1.0.0 - Self-Healing Cloud Lakehouse](https://github.com/Harshithakandukuri15/nexusdata-self-healing-lakehouse/releases/tag/v1.0.0)

## Dataset Attribution

Chen, D. (2012). Online Retail II.
UCI Machine Learning Repository.

https://archive.ics.uci.edu/dataset/502/online+retail+ii

License: Creative Commons Attribution 4.0.

## Limitations

- Experimental portfolio platform, not a production service.
- Cloud processing uses historical file-based replay.
- Anomaly evaluation uses synthetic examples.
- Recovery is restricted to supported faults and isolated experiments.
- Benchmarks measure local components, not distributed end-to-end throughput.
- The public demonstration contains sanitized historical snapshots.
- Some report fields are intentionally excluded or redacted.
- Production authentication and a live public backend remain future work.

## Author

**Harshitha Kandukuri**

Master's in Data Engineering and Artificial Intelligence

ESILV, Paris, France

[GitHub Profile](https://github.com/Harshithakandukuri15)
