"""Domain rules for fault reports: validation, status workflow and KPIs.

Kept free of Flask and database code so it can be unit tested in isolation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from statistics import mean

SEVERITIES = ("low", "medium", "high", "critical")
STATUSES = ("open", "in_progress", "closed")

# Allowed status transitions (state transition model, see docs/test-plan.md).
TRANSITIONS: dict[str, set[str]] = {
    "open": {"in_progress", "closed"},
    "in_progress": {"open", "closed"},
    "closed": set(),
}

VEHICLE_ID_PATTERN = re.compile(r"^[A-Z]{2,4}-\d{3,5}$")
DESCRIPTION_MIN = 10
DESCRIPTION_MAX = 500
COMPONENT_MAX = 60


@dataclass
class Fault:
    id: int
    vehicle_id: str
    component: str
    severity: str
    description: str
    status: str
    created_at: datetime
    closed_at: datetime | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "component": self.component,
            "severity": self.severity,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at.isoformat(timespec="seconds"),
            "closed_at": self.closed_at.isoformat(timespec="seconds") if self.closed_at else None,
        }


def _clean_text(value: object) -> str | None:
    """Return the value without surrounding spaces, or None if it is not a string."""
    if not isinstance(value, str):
        return None
    return value.strip()


def validate_fault(payload: dict) -> dict[str, str]:
    """Return a dict of field -> error message. Empty dict means valid."""
    errors: dict[str, str] = {}

    vehicle_id = str(payload.get("vehicle_id", "")).strip()
    if not VEHICLE_ID_PATTERN.fullmatch(vehicle_id):
        errors["vehicle_id"] = "Vehicle ID must look like LOC-1234 (2-4 capital letters, dash, 3-5 digits)."

    component = _clean_text(payload.get("component", ""))
    if component is None:
        errors["component"] = "Component must be text."
    elif not component:
        errors["component"] = "Component is required."
    elif len(component) > COMPONENT_MAX:
        errors["component"] = f"Component must be at most {COMPONENT_MAX} characters."

    severity = str(payload.get("severity", "")).strip().lower()
    if severity not in SEVERITIES:
        errors["severity"] = f"Severity must be one of: {', '.join(SEVERITIES)}."

    description = _clean_text(payload.get("description", ""))
    if description is None:
        errors["description"] = "Description must be text."
    elif not DESCRIPTION_MIN <= len(description) <= DESCRIPTION_MAX:
        errors["description"] = f"Description must be between {DESCRIPTION_MIN} and {DESCRIPTION_MAX} characters."

    return errors


def can_transition(current: str, target: str) -> bool:
    return target in TRANSITIONS.get(current, set())


def mean_time_to_repair_hours(faults: list[Fault]) -> float | None:
    """Average hours between creation and closing, over closed faults only."""
    durations = [
        (f.closed_at - f.created_at).total_seconds() / 3600
        for f in faults
        if f.status == "closed" and f.closed_at is not None
    ]
    return round(mean(durations), 1) if durations else None


def kpis(faults: list[Fault]) -> dict:
    open_faults = [f for f in faults if f.status != "closed"]
    closed = len(faults) - len(open_faults)
    return {
        "total": len(faults),
        "open": len(open_faults),
        "critical_open": sum(1 for f in open_faults if f.severity == "critical"),
        "closure_rate_percent": round(100 * closed / len(faults), 1) if faults else 0.0,
        "mttr_hours": mean_time_to_repair_hours(faults),
        "open_by_severity": {s: sum(1 for f in open_faults if f.severity == s) for s in SEVERITIES},
    }
