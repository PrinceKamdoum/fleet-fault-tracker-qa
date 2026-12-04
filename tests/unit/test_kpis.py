"""KPI calculations used on the dashboard."""

from datetime import datetime, timedelta

import pytest

from app.domain import Fault, kpis, mean_time_to_repair_hours

pytestmark = pytest.mark.unit

T0 = datetime(2026, 1, 1, 8, 0)


def make(fid, severity="low", status="open", repair_hours=None):
    closed_at = T0 + timedelta(hours=repair_hours) if repair_hours is not None else None
    return Fault(fid, "LOC-1000", "Brake", severity, "Test fault entry.", status, T0, closed_at)


def test_kpis_for_empty_fleet():
    result = kpis([])
    assert result["total"] == 0
    assert result["open"] == 0
    assert result["closure_rate_percent"] == 0.0
    assert result["mttr_hours"] is None


def test_mttr_uses_only_closed_faults():
    faults = [make(1, status="closed", repair_hours=4), make(2, status="closed", repair_hours=10), make(3)]
    assert mean_time_to_repair_hours(faults) == 7.0


def test_mttr_is_none_without_closed_faults():
    assert mean_time_to_repair_hours([make(1), make(2, status="in_progress")]) is None


def test_open_counts_and_closure_rate():
    faults = [
        make(1, "critical"),
        make(2, "critical", status="in_progress"),
        make(3, "critical", status="closed", repair_hours=2),
        make(4, "low", status="closed", repair_hours=1),
    ]
    result = kpis(faults)
    assert result["open"] == 2
    assert result["critical_open"] == 2
    assert result["closure_rate_percent"] == 50.0
    assert result["open_by_severity"] == {"low": 0, "medium": 0, "high": 0, "critical": 2}


def test_closure_rate_is_rounded():
    faults = [make(1, status="closed", repair_hours=1), make(2), make(3)]
    assert kpis(faults)["closure_rate_percent"] == 33.3
