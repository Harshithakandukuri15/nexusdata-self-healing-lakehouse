# Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application and pipeline implementation |
| SQL | Analytical transformations |
| Apache Kafka | Transaction event ingestion |
| Docker Compose | Local Kafka infrastructure |
| PySpark | Distributed data processing |
| Spark Structured Streaming | Checkpointed stream processing |
| Delta Lake | Lakehouse storage and transactional operations |
| Pandas | Local analytics and monitoring |
| NumPy | Numerical feature processing |
| Scikit-learn | Isolation Forest anomaly detection |
| Databricks | Managed cloud processing |
| Databricks Jobs | Automated cloud workflow |
| Streamlit | Interactive monitoring dashboard |
| Plotly | Interactive visualizations |
| Pytest | Automated testing |
| GitHub Actions | Continuous integration |
| Git | Source control |

## Design Rationale

Kafka decouples event generation from consumption.

Spark supports distributed transformations and
checkpointed streaming.

Delta Lake supports transactional storage, MERGE,
schema enforcement and versioned data operations.

Isolation Forest and robust statistical scoring
provide complementary anomaly detection methods.

Databricks provides managed cloud execution without
maintaining a dedicated Spark cluster.

Streamlit provides a lightweight Python interface for
monitoring and demonstration.
