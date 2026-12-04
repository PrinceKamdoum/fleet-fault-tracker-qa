import pytest

from app import create_app


@pytest.fixture
def app():
    """Fresh app with an empty in-memory database for every test (test isolation)."""
    app = create_app(":memory:")
    yield app
    app.extensions["repo"].close()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def valid_fault():
    return {
        "vehicle_id": "LOC-1042",
        "component": "Traction converter",
        "severity": "critical",
        "description": "Converter trips during acceleration above 60 km/h.",
    }
