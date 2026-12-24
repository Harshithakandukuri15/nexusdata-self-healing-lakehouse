# Phase 9 - Monitoring Dashboard and Performance Benchmarking

## Overview

NexusData provides a Streamlit-based control center for
business analytics, data quality, anomaly detection,
controlled recovery, cloud operations and performance.

## Dashboard Pages

1. Platform Overview
2. Business Intelligence
3. Data Quality
4. AI Anomaly Intelligence
5. Self-Healing
6. Cloud Operations
7. Performance
8. System Reports

## Architecture

Local pipeline reports and transaction JSONL
    -> Monitoring report loader
    -> Business metric computation
    -> Streamlit dashboard
    -> Interactive Plotly visualizations

Databricks Jobs API via authenticated CLI
    -> Cloud monitoring snapshot
    -> Cloud operations dashboard

## Run the Dashboard

From the repository root:

```powershell
python -m streamlit run dashboard/app.py
```

Open http://localhost:8501.

## Refresh Cloud Monitoring

```powershell
python -m src.monitoring.cloud_monitor
```

This operation reads job status without triggering a job.

## Execute Benchmarks

```powershell
python -m src.benchmarking.benchmark_pipeline
```

The benchmark performs one warm-up and five measured
repetitions and reports median wall-clock execution time.

## Data Provenance

Business metrics use the original historical transaction
replay dataset.

Quality, anomaly and recovery metrics use generated
local pipeline reports.

Cloud workflow monitoring uses a timestamped Databricks
job status snapshot.

Generated datasets and reports are excluded from Git.

## Testing

The monitoring components include unit tests for report
loading, business calculations, cloud response parsing,
invalid data handling and benchmark measurements.

The dashboard is also checked with Streamlit AppTest
across all eight navigation pages.

## Limitations

- This is a local monitoring application.
- Cloud status is refreshed on demand.
- Cloud monitoring does not provide live Delta table queries.
- Historical transaction replay is not live business traffic.
- Business dashboard calculations use floating-point values.
- Synthetic anomalies are not independently labelled fraud.
- Benchmarks measure local components, not distributed
  end-to-end throughput.
- No production authentication or multi-user access is provided.
