# NexusData


## NexusData v2.0.0 - Intelligence Platform

A modern React and TypeScript intelligence workspace
powered by FastAPI and the original self-healing lakehouse.

### Dashboard modules

| Module | Capability |
|---|---|
| Operations Overview | Pipeline health and operational KPIs |
| Business Intelligence | Revenue and product analytics |
| Data Quality | Quality scoring and validation |
| AI Intelligence | Machine learning anomaly exploration |
| Self-Healing | Historical recovery replay |
| Cloud Operations | Databricks execution snapshots |
| Performance Lab | Local component benchmarks |
| System Reports | Evidence inspection and JSON exports |

### Verified engineering results

| Test suite | Passed |
|---|---:|
| Original non-integration pipeline | 113 |
| FastAPI backend | 18 |
| Playwright browser tests | 12 |
| Total | 143 |

34 external integration tests were deselected.

### Frontend technology

React 19, TypeScript, FastAPI, Vite, Recharts,
Lucide icons and Playwright.

Features include responsive layouts, dark and light
themes, interactive filtering and lazy-loaded modules.

### Start NexusData v2

With the original project environment and reports available,
execute these commands in Windows PowerShell:

    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    cd frontend
    npm.cmd ci
    cd ..
    .\scripts\start_nexusdata_v2.ps1

Dashboard: http://127.0.0.1:5173

API documentation: http://127.0.0.1:8000/docs

### Technical documentation

- [FastAPI backend](docs/phase_11_fastapi_backend.md)
- [React frontend](docs/phase_12_react_frontend.md)
- [Dashboard modules](docs/phase_13_dashboard_modules.md)
- [Integration testing](docs/phase_14_integration_testing.md)
- [Version 2 release notes](docs/release_v2.md)

### Evaluation scope

Cloud execution snapshots are historical.
Recovery playback is read-only.
Performance benchmarks describe local components.
Local data and execution reports are excluded from Git.
Production authentication and deployment are future work.

The original Streamlit application remains available.



### Self-Healing Cloud Lakehouse & Real-Time Data Intelligence Platform

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Apache Kafka](https://img.shields.io/badge/Apache-Kafka-black)
![Apache Spark](https://img.shields.io/badge/Apache-Spark-orange)
![Delta Lake](https://img.shields.io/badge/Delta-Lake-blue)
![Databricks](https://img.shields.io/badge/Cloud-Databricks-red)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red)
![CI](https://github.com/Harshithakandukuri15/nexusdata-self-healing-lakehouse/actions/workflows/ci.yml/badge.svg)

## Overview

NexusData is a hybrid data engineering platform that
combines transaction event ingestion, distributed
processing, transactional lakehouse storage, automated
data quality checks, anomaly detection, controlled
self-healing and cloud workflow monitoring.

The project uses historical retail transaction replay
to demonstrate realistic data engineering failure
scenarios in a controlled environment.

## Key Capabilities

- Historical transaction event generation.
- Kafka-based event ingestion.
- PySpark Structured Streaming.
- Bronze, Silver and Gold Delta Lake layers.
- Data validation and quarantine.
- Isolation Forest and robust statistical anomaly scoring.
- Trusted source recovery and duplicate suppression.
- Controlled Delta Lake recovery and version operations.
- Databricks serverless cloud processing.
- Automated cloud jobs.
- Interactive eight-page monitoring dashboard.
- Repeated performance benchmarks.
- Automated testing and continuous integration.

## Architecture

```mermaid
flowchart LR
    A["Retail Dataset"] --> B["Event Generation"]
    B --> C["Kafka"]
    C --> D["PySpark"]
    D --> E["Delta Lake"]
    E --> F["Quality and AI"]
    F --> G["Controlled Recovery"]
    E --> H["Business Analytics"]
    G --> I["Monitoring Dashboard"]
    H --> I
    B --> J["Cloud File Replay"]
    J --> K["Databricks Jobs"]
    K --> I
```

See the [Detailed Architecture](docs/architecture.md).

## Verified Results

The controlled replay processes 10,600 events,
including 600 deliberately injected faulty or duplicate
events.

The pipeline demonstrates 10,000 clean transactions,
500 supported repairs and 100 duplicate suppressions.

See [Measured Project Results](docs/final_results.md)
for actual recovery latency, benchmark measurements,
cloud task results and automated test counts.

## Dashboard

The NexusData Control Center contains:

1. Platform Overview
2. Business Intelligence
3. Data Quality
4. AI Anomaly Intelligence
5. Self-Healing
6. Cloud Operations
7. Performance
8. System Reports

Run after generating the required data and reports:

```powershell
python -m streamlit run dashboard/app.py
```

Open http://localhost:8501.

## Technology Stack

Python, SQL, Kafka, Docker, PySpark, Delta Lake,
Scikit-learn, Databricks, Streamlit, Plotly,
Pytest and GitHub Actions.

See [Technology Stack](docs/technology_stack.md).

## Repository Structure

```text
nexusdata-self-healing-lakehouse/
    config/
    dashboard/
    data/
    docs/
    infrastructure/
    scripts/
    src/
        ingestion/
        processing/
        lakehouse/
        quality/
        recovery/
        monitoring/
        benchmarking/
    tests/
    outputs/
    .github/workflows/
    requirements.txt
    README.md
```

Generated datasets and reports are not committed.

## Getting Started

See [Installation and Execution](docs/installation_and_execution.md)
for environment setup and pipeline prerequisites.

## Cloud Deployment

The Databricks implementation uses uploaded historical
files, managed Delta tables and automated serverless
processing.

See [Cloud Deployment](docs/phase_08_cloud_deployment.md).

## Testing

```powershell
python -m pytest -m "not integration" -q
```

GitHub Actions runs the non-integration test suite.

## Documentation

- [Architecture](docs/architecture.md)
- [Technology Stack](docs/technology_stack.md)
- [Verified Results](docs/final_results.md)
- [Installation Guide](docs/installation_and_execution.md)
- [Demonstration Guide](docs/demo_guide.md)
- [Delta Lakehouse](docs/phase_05_delta_lakehouse.md)
- [Quality Engineering](docs/phase_06_quality_intelligence.md)
- [Self-Healing](docs/phase_07_self_healing.md)
- [Cloud Deployment](docs/phase_08_cloud_deployment.md)
- [Monitoring Dashboard](docs/phase_09_monitoring_dashboard.md)
- [Development History](docs/development_history.md)

## Dataset Attribution

Chen, D. (2012). Online Retail II.
UCI Machine Learning Repository.

https://archive.ics.uci.edu/dataset/502/online+retail+ii

Dataset license: Creative Commons Attribution 4.0.

## Limitations

This is a portfolio and experimental engineering
platform, not a production commercial service.

The cloud implementation uses file-based historical
replay rather than continuous local Kafka connectivity.

Anomaly evaluation uses synthetic examples.
Recovery is restricted to supported faults and
isolated sandbox experiments.

Performance results are environment-specific.

## Author

**Harshitha Kandukuri**

Master's in Data Engineering and Artificial Intelligence

ESILV, Paris, France
