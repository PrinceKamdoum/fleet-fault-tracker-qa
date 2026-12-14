"""REST API tests: status codes, payload contract and error handling."""

import pytest

pytestmark = pytest.mark.api


def create(client, payload):
    return client.post("/api/faults", json=payload)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_create_fault_returns_201_and_contract(client, valid_fault):
    response = create(client, valid_fault)
    assert response.status_code == 201
    body = response.get_json()
    assert set(body) == {
        "id",
        "vehicle_id",
        "component",
        "severity",
        "description",
        "status",
        "created_at",
        "closed_at",
    }
    assert body["status"] == "open"
    assert body["closed_at"] is None


def test_create_normalises_input(client, valid_fault):
    body = create(client, {**valid_fault, "severity": " HIGH ", "component": "  Pantograph "}).get_json()
    assert body["severity"] == "high"
    assert body["component"] == "Pantograph"


def test_create_with_invalid_data_returns_422_with_field_errors(client, valid_fault):
    response = create(client, {**valid_fault, "vehicle_id": "bad", "severity": "urgent"})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]) == {"vehicle_id", "severity"}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("component", 123),  # a number as component
        ("description", 12345678901),  # a number long enough to pass the length check
        ("component", True),  # a boolean
        ("component", None),  # JSON null
    ],
)
def test_create_with_non_string_field_returns_422(client, valid_fault, field, value):
    response = create(client, {**valid_fault, field: value})
    assert response.status_code == 422
    assert field in response.get_json()["errors"]


@pytest.mark.parametrize("body", ["not json", "[1, 2]", ""])
def test_create_rejects_non_object_body(client, body):
    response = client.post("/api/faults", data=body, content_type="application/json")
    assert response.status_code == 400


def test_get_unknown_fault_returns_404(client):
    assert client.get("/api/faults/999").status_code == 404


def test_list_filters_by_status_and_severity(client, valid_fault):
    first = create(client, valid_fault).get_json()
    create(client, {**valid_fault, "severity": "low"})
    client.patch(f"/api/faults/{first['id']}", json={"status": "closed"})

    assert len(client.get("/api/faults").get_json()) == 2
    assert [f["severity"] for f in client.get("/api/faults?status=open").get_json()] == ["low"]
    assert [f["id"] for f in client.get("/api/faults?severity=critical").get_json()] == [first["id"]]


@pytest.mark.parametrize("query", ["status=archived", "severity=urgent"])
def test_list_rejects_unknown_filter_values(client, query):
    assert client.get(f"/api/faults?{query}").status_code == 400


def test_full_lifecycle_open_to_closed(client, valid_fault):
    fid = create(client, valid_fault).get_json()["id"]
    assert client.patch(f"/api/faults/{fid}", json={"status": "in_progress"}).status_code == 200
    closed = client.patch(f"/api/faults/{fid}", json={"status": "closed"}).get_json()
    assert closed["status"] == "closed"
    assert closed["closed_at"] is not None


def test_reopening_closed_fault_returns_409(client, valid_fault):
    fid = create(client, valid_fault).get_json()["id"]
    client.patch(f"/api/faults/{fid}", json={"status": "closed"})
    response = client.patch(f"/api/faults/{fid}", json={"status": "open"})
    assert response.status_code == 409
    assert client.get(f"/api/faults/{fid}").get_json()["status"] == "closed"


@pytest.mark.parametrize("payload", [{}, {"status": "done"}])
def test_patch_with_invalid_status_returns_400(client, valid_fault, payload):
    fid = create(client, valid_fault).get_json()["id"]
    assert client.patch(f"/api/faults/{fid}", json=payload).status_code == 400


def test_patch_unknown_fault_returns_404(client):
    assert client.patch("/api/faults/42", json={"status": "closed"}).status_code == 404


@pytest.mark.parametrize("body", [[1], [], "abc", 42])
def test_patch_with_non_object_body_returns_400(client, valid_fault, body):
    fid = create(client, valid_fault).get_json()["id"]
    response = client.patch(f"/api/faults/{fid}", json=body)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be a JSON object."}


def test_kpis_endpoint_reflects_changes(client, valid_fault):
    assert client.get("/api/kpis").get_json()["open"] == 0
    fid = create(client, valid_fault).get_json()["id"]
    assert client.get("/api/kpis").get_json()["critical_open"] == 1
    client.patch(f"/api/faults/{fid}", json={"status": "closed"})
    result = client.get("/api/kpis").get_json()
    assert result["critical_open"] == 0
    assert result["closure_rate_percent"] == 100.0
