"""Server-side checks of the HTML pages (fast, without a browser)."""

import pytest

pytestmark = pytest.mark.api


def test_dashboard_empty_state(client):
    html = client.get("/").get_data(as_text=True)
    assert "No faults reported yet." in html


def test_form_shows_errors_and_keeps_input(client):
    response = client.post("/faults/new", data={"vehicle_id": "LOC-1", "component": "Brake"})
    html = response.get_data(as_text=True)
    assert response.status_code == 422
    assert 'data-testid="error-vehicle_id"' in html
    assert 'value="Brake"' in html


def test_invalid_status_change_is_refused(client, valid_fault):
    fid = client.post("/api/faults", json=valid_fault).get_json()["id"]
    client.post(f"/faults/{fid}/status", data={"status": "closed"})
    html = client.post(f"/faults/{fid}/status", data={"status": "open"}, follow_redirects=True).get_data(as_text=True)
    assert "is not allowed" in html


def test_status_change_on_unknown_fault_returns_404(client):
    assert client.post("/faults/77/status", data={"status": "closed"}).status_code == 404


def test_valid_form_creates_fault_and_redirects(client, valid_fault):
    response = client.post("/faults/new", data=valid_fault)
    assert response.status_code == 302
    html = client.get("/").get_data(as_text=True)
    assert "Fault #1 for LOC-1042 was created." in html


def test_seeded_app_has_demo_data():
    from app import create_app

    app = create_app(":memory:", seed=True)
    assert len(app.test_client().get("/api/faults").get_json()) == 4
    app.extensions["repo"].seed_demo_data()  # seeding twice must not duplicate data
    assert len(app.test_client().get("/api/faults").get_json()) == 4
    app.extensions["repo"].close()
