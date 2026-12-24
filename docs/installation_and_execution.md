# Installation and Execution

## Prerequisites

- Python 3.11
- Java 21
- Git
- Docker Desktop for local Kafka
- Databricks CLI for cloud monitoring

## Clone the Repository

```powershell
git clone https://github.com/Harshithakandukuri15/nexusdata-self-healing-lakehouse.git
cd nexusdata-self-healing-lakehouse
```

## Python Environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

## Dataset

Download Online Retail II from the UCI Machine
Learning Repository:

https://archive.ics.uci.edu/dataset/502/online+retail+ii

Place the extracted workbook at:

`data/raw/online_retail_II.xlsx`

Dataset license: CC BY 4.0.

## Generate Historical Events

```powershell
python -m src.ingestion.event_generator --limit 10000
python -m src.ingestion.fault_injector
```

## Local Kafka

```powershell
docker compose -f infrastructure/docker-compose.yml up -d
```

Follow the ingestion documentation and existing producer
and consumer modules before starting Spark processing.

## Spark Configuration on Windows

```powershell
$env:SPARK_HOME = (python -c "import pyspark; from pathlib import Path; print(Path(pyspark.__file__).parent)").Trim()
$env:PYSPARK_PYTHON = (Get-Command python).Source
$env:PYSPARK_DRIVER_PYTHON = $env:PYSPARK_PYTHON
$env:SPARK_LOCAL_IP = "127.0.0.1"
```

## Lakehouse and Recovery

After completing the Kafka ingestion prerequisites:

```powershell
python -m src.processing.spark_streaming --available-now
python -m src.lakehouse.lakehouse_pipeline
python -m src.quality.extract_quality_input
python -m src.quality.quality_pipeline
python -m src.recovery.recovery_pipeline
```

Use the phase documentation for input requirements,
checkpoint handling and controlled recovery details.

## Databricks

See [Cloud Deployment](phase_08_cloud_deployment.md).

Authenticate through the Databricks CLI using a
locally configured NEXUSDATA profile.

## Monitoring

```powershell
python -m src.monitoring.cloud_monitor
python -m src.benchmarking.benchmark_pipeline
python -m streamlit run dashboard/app.py
```

Open http://localhost:8501.

Generated reports and datasets are intentionally
excluded from Git. Generate them locally before
expecting a fully populated dashboard.

## Automated Tests

```powershell
python -m pytest -m "not integration" -q
```

Integration tests require the corresponding pipeline
artifacts and infrastructure.

## Stop Local Services

Stop Streamlit with Ctrl+C.

```powershell
docker compose -f infrastructure/docker-compose.yml stop
```
