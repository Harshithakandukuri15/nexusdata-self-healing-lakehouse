import json
from datetime import datetime, timezone

from backend.core.settings import OUTPUTS_DIR, REPORTS


def sanitize(value):
    sensitive = {
        "token",
        "access_token",
        "refresh_token",
        "password",
        "client_secret",
        "authorization",
        "email",
        "user_name",
        "username",
        "host",
        "workspace_url",
        "run_page_url",
        "sandbox_path",
    }

    if isinstance(value, dict):
        return {
            key: sanitize(item)
            for key, item in value.items()
            if key.lower() not in sensitive
        }

    if isinstance(value, list):
        return [sanitize(item) for item in value]

    return value


def resolve_report(name):
    if name not in REPORTS:
        return None

    for filename in REPORTS[name]:
        path = OUTPUTS_DIR / filename

        if (
            path.is_file()
            and path.resolve().is_relative_to(OUTPUTS_DIR.resolve())
        ):
            return path

    return None


def load_report(name):
    path = resolve_report(name)

    if path is None:
        return {
            "name": name,
            "available": False,
            "source": None,
            "data": None,
            "message": "Report has not been located.",
        }

    try:
        with path.open("r", encoding="utf-8-sig") as file:
            data = json.load(file)

        if not isinstance(data, (dict, list)):
            raise ValueError("Unexpected report structure")

        return {
            "name": name,
            "available": True,
            "source": path.name,
            "updated_at": datetime.fromtimestamp(
                path.stat().st_mtime,
                tz=timezone.utc,
            ).isoformat(),
            "data": sanitize(data),
        }

    except (OSError, ValueError):
        return {
            "name": name,
            "available": False,
            "source": path.name,
            "data": None,
            "message": "Report could not be read.",
        }


def report_inventory():
    inventory = []

    for name in REPORTS:
        report = load_report(name)

        inventory.append({
            key: value
            for key, value in report.items()
            if key != "data"
        })

    return inventory
