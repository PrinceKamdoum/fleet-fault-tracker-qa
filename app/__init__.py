"""Fleet Fault Tracker: a small web app used as the system under test."""

from __future__ import annotations

import os

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for

from app.domain import SEVERITIES, STATUSES, can_transition, kpis, validate_fault
from app.repository import FaultRepository


def create_app(db_path: str = ":memory:", seed: bool = False) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-key")
    repo = FaultRepository(db_path)
    if seed:
        repo.seed_demo_data()
    app.extensions["repo"] = repo

    # ---------- REST API ----------

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/faults")
    def list_faults():
        status = request.args.get("status")
        severity = request.args.get("severity")
        if status and status not in STATUSES:
            return jsonify(error=f"Unknown status '{status}'."), 400
        if severity and severity not in SEVERITIES:
            return jsonify(error=f"Unknown severity '{severity}'."), 400
        return jsonify([f.to_dict() for f in repo.list(status=status, severity=severity)])

    @app.post("/api/faults")
    def create_fault():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Request body must be a JSON object."), 400
        errors = validate_fault(payload)
        if errors:
            return jsonify(errors=errors), 422
        fault = repo.add(
            payload["vehicle_id"].strip(),
            payload["component"].strip(),
            payload["severity"].strip().lower(),
            payload["description"].strip(),
        )
        return jsonify(fault.to_dict()), 201

    @app.get("/api/faults/<int:fault_id>")
    def get_fault(fault_id: int):
        fault = repo.get(fault_id)
        if fault is None:
            return jsonify(error="Fault not found."), 404
        return jsonify(fault.to_dict())

    @app.patch("/api/faults/<int:fault_id>")
    def update_status(fault_id: int):
        fault = repo.get(fault_id)
        if fault is None:
            return jsonify(error="Fault not found."), 404
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="Request body must be a JSON object."), 400
        target = payload.get("status")
        if target not in STATUSES:
            return jsonify(error=f"Status must be one of: {', '.join(STATUSES)}."), 400
        if not can_transition(fault.status, target):
            return jsonify(error=f"Transition {fault.status} -> {target} is not allowed."), 409
        return jsonify(repo.set_status(fault_id, target).to_dict())

    @app.get("/api/kpis")
    def get_kpis():
        return jsonify(kpis(repo.list()))

    # ---------- HTML pages ----------

    @app.get("/")
    def dashboard():
        faults = repo.list()
        return render_template("dashboard.html", faults=faults, kpis=kpis(faults))

    @app.route("/faults/new", methods=["GET", "POST"])
    def new_fault():
        form = request.form.to_dict() if request.method == "POST" else {}
        errors: dict[str, str] = {}
        if request.method == "POST":
            errors = validate_fault(form)
            if not errors:
                fault = repo.add(
                    form["vehicle_id"].strip(),
                    form["component"].strip(),
                    form["severity"].strip().lower(),
                    form["description"].strip(),
                )
                flash(f"Fault #{fault.id} for {fault.vehicle_id} was created.")
                return redirect(url_for("dashboard"))
        return render_template("new_fault.html", form=form, errors=errors, severities=SEVERITIES), (
            422 if errors else 200
        )

    @app.post("/faults/<int:fault_id>/status")
    def change_status(fault_id: int):
        fault = repo.get(fault_id) or abort(404)
        target = request.form.get("status", "")
        if can_transition(fault.status, target):
            repo.set_status(fault_id, target)
            flash(f"Fault #{fault_id} is now {target.replace('_', ' ')}.")
        else:
            flash(f"Fault #{fault_id}: change from {fault.status} to {target} is not allowed.")
        return redirect(url_for("dashboard"))

    return app


if __name__ == "__main__":  # pragma: no cover
    create_app("faults.db", seed=True).run(debug=True)
