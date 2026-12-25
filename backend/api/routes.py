from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from backend.core.settings import API_VERSION, REPORTS
from backend.services.business import get_business_metrics
from backend.services.reports import load_report, report_inventory


router = APIRouter()


@router.get("/health", tags=["System"])
def health():
    return {
        "status": "ok",
        "application": "NexusData",
        "version": API_VERSION,
        "mode": "read-only",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/overview", tags=["Overview"])
def overview():
    inventory = report_inventory()

    return {
        "application": "NexusData",
        "version": API_VERSION,
        "data_mode": "Historical execution snapshots",
        "business": get_business_metrics(),
        "lakehouse": load_report("lakehouse"),
        "quality": load_report("quality"),
        "recovery": load_report("recovery"),
        "cloud": load_report("cloud"),
        "reports_available": sum(
            item["available"] for item in inventory
        ),
        "reports_total": len(inventory),
    }


@router.get("/business", tags=["Business"])
def business():
    return get_business_metrics()


@router.get("/quality", tags=["Data Quality"])
def quality():
    return {
        "summary": load_report("quality"),
        "incidents": load_report("incidents"),
    }


@router.get("/anomalies", tags=["AI Intelligence"])
def anomalies():
    return {
        "evaluation": load_report("quality"),
        "observations": load_report("anomalies"),
    }


@router.get("/recovery", tags=["Self-Healing"])
def recovery():
    return {
        "summary": load_report("recovery"),
        "audit": load_report("recovery_audit"),
        "execution_enabled": False,
        "scope": "Previously executed recovery experiments",
    }


@router.get("/cloud", tags=["Cloud Operations"])
def cloud():
    return {
        "mode": "Stored execution snapshot",
        "report": load_report("cloud"),
    }


@router.get("/performance", tags=["Performance"])
def performance():
    return load_report("performance")


@router.get("/reports", tags=["Reports"])
def reports():
    return report_inventory()


@router.get("/reports/{name}", tags=["Reports"])
def report_detail(name: str):
    if name not in REPORTS:
        raise HTTPException(
            status_code=404,
            detail="Unknown report",
        )

    return load_report(name)
