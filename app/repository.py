"""SQLite storage for fault reports."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from app.domain import Fault

SCHEMA = """
CREATE TABLE IF NOT EXISTS faults (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id TEXT NOT NULL,
    component TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    closed_at TEXT
);
"""


class FaultRepository:
    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    @staticmethod
    def _row_to_fault(row: sqlite3.Row) -> Fault:
        return Fault(
            id=row["id"],
            vehicle_id=row["vehicle_id"],
            component=row["component"],
            severity=row["severity"],
            description=row["description"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
            closed_at=datetime.fromisoformat(row["closed_at"]) if row["closed_at"] else None,
        )

    def add(
        self, vehicle_id: str, component: str, severity: str, description: str, created_at: datetime | None = None
    ) -> Fault:
        created = (created_at or datetime.now()).isoformat(timespec="seconds")
        cur = self._conn.execute(
            "INSERT INTO faults (vehicle_id, component, severity, description, created_at) VALUES (?, ?, ?, ?, ?)",
            (vehicle_id, component, severity, description, created),
        )
        self._conn.commit()
        return self.get(cur.lastrowid)

    def get(self, fault_id: int) -> Fault | None:
        row = self._conn.execute("SELECT * FROM faults WHERE id = ?", (fault_id,)).fetchone()
        return self._row_to_fault(row) if row else None

    def list(self, status: str | None = None, severity: str | None = None) -> list[Fault]:
        query, params = "SELECT * FROM faults WHERE 1=1", []
        if status:
            query += " AND status = ?"
            params.append(status)
        if severity:
            query += " AND severity = ?"
            params.append(severity)
        query += " ORDER BY id DESC"
        return [self._row_to_fault(r) for r in self._conn.execute(query, params).fetchall()]

    def set_status(self, fault_id: int, status: str, now: datetime | None = None) -> Fault:
        closed_at = (now or datetime.now()).isoformat(timespec="seconds") if status == "closed" else None
        self._conn.execute("UPDATE faults SET status = ?, closed_at = ? WHERE id = ?", (status, closed_at, fault_id))
        self._conn.commit()
        return self.get(fault_id)

    def seed_demo_data(self) -> None:
        """A few realistic records so the dashboard is not empty in a demo."""
        if self.list():
            return
        base = datetime.now() - timedelta(days=3)
        samples = [
            ("LOC-1042", "Traction converter", "critical", "Converter trips during acceleration above 60 km/h."),
            ("LOC-1042", "Pantograph", "high", "Pantograph lowering slower than specified in depot test."),
            ("EMU-207", "Door system", "medium", "Door 3 left side reports intermittent obstacle detection."),
            ("LOC-1310", "HVAC", "low", "Cab air conditioning noise above usual level."),
        ]
        for i, (vid, comp, sev, desc) in enumerate(samples):
            fault = self.add(vid, comp, sev, desc, created_at=base + timedelta(hours=6 * i))
            if i == 1:
                self.set_status(fault.id, "closed", now=base + timedelta(hours=6 * i + 20))
