"""Start the real app on a free local port so Playwright can test it in a browser."""

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app


@pytest.fixture
def live_server():
    app = create_app(":memory:")
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)
    app.extensions["repo"].close()
