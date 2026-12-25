import json

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services import reports
from backend.services.business import aggregate_transactions


client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["application"] == "NexusData Intelligence API"


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.parametrize(
    "endpoint",
    [
        "overview",
        "business",
        "quality",
        "anomalies",
        "recovery",
        "cloud",
        "performance",
        "reports",
    ],
)
def test_dashboard_endpoints(endpoint):
    response = client.get(f"/api/v1/{endpoint}")
    assert response.status_code == 200


def test_unknown_report():
    response = client.get("/api/v1/reports/not-a-report")
    assert response.status_code == 404


def test_missing_report(monkeypatch, tmp_path):
    monkeypatch.setattr(reports, "OUTPUTS_DIR", tmp_path)

    result = reports.load_report("quality")

    assert result["available"] is False
    assert result["data"] is None


def test_valid_report(monkeypatch, tmp_path):
    monkeypatch.setattr(reports, "OUTPUTS_DIR", tmp_path)

    path = tmp_path / "phase06_quality_report.json"

    path.write_text(
        json.dumps({"status": "PASS", "records": 100}),
        encoding="utf-8",
    )

    result = reports.load_report("quality")

    assert result["available"] is True
    assert result["data"]["records"] == 100


def test_invalid_report(monkeypatch, tmp_path):
    monkeypatch.setattr(reports, "OUTPUTS_DIR", tmp_path)

    path = tmp_path / "phase06_quality_report.json"
    path.write_text("invalid json", encoding="utf-8")

    assert reports.load_report("quality")["available"] is False


def test_sensitive_keys_removed():
    result = reports.sanitize({
        "access_token": "secret",
        "nested": {"password": "secret", "count": 10},
    })

    assert "access_token" not in result
    assert "password" not in result["nested"]
    assert result["nested"]["count"] == 10


def test_recovery_is_read_only():
    response = client.get("/api/v1/recovery")

    assert response.json()["execution_enabled"] is False
    assert client.post("/api/v1/recovery").status_code == 405


def test_local_frontend_cors():
    response = client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.headers["access-control-allow-origin"] == (
        "http://localhost:5173"
    )


def test_business_aggregation(tmp_path):
    path = tmp_path / "transactions.jsonl"

    events = [
        {
            "quantity": "2",
            "unit_price": "10",
            "event_type": "SALE",
            "invoice_id": "A1",
            "customer_id": "C1",
            "product_id": "P1",
            "country": "France",
            "transaction_time": "2009-12-01T10:00:00",
        },
        {
            "quantity": "-1",
            "unit_price": "10",
            "event_type": "RETURN",
            "invoice_id": "A2",
            "customer_id": "C1",
            "product_id": "P1",
            "country": "France",
            "transaction_time": "2009-12-01T11:00:00",
        },
    ]

    path.write_text(
        "\n".join(json.dumps(event) for event in events),
        encoding="utf-8",
    )

    result = aggregate_transactions(
        str(path),
        path.stat().st_mtime_ns,
    )

    assert result["overview"]["transactions"] == 2
    assert result["overview"]["gross_revenue"] == 20
    assert result["overview"]["net_revenue"] == 10
    assert result["overview"]["customers"] == 1
