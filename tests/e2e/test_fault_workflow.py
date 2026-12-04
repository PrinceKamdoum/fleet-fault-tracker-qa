"""End-to-end tests in a real browser (Chromium via Playwright)."""

import re

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.pages.dashboard_page import DashboardPage
from tests.e2e.pages.new_fault_page import NewFaultPage

pytestmark = pytest.mark.e2e


def report_fault(page: Page, live_server: str, **fields) -> DashboardPage:
    dashboard = DashboardPage(page, live_server).open()
    dashboard.go_to_new_fault()
    form = NewFaultPage(page)
    form.fill(**fields)
    form.submit.click()
    return dashboard


def test_empty_dashboard(page: Page, live_server):
    dashboard = DashboardPage(page, live_server).open()
    expect(dashboard.empty_state).to_be_visible()
    expect(dashboard.open_count).to_have_text("0")


def test_report_fault_updates_table_and_kpis(page: Page, live_server):
    dashboard = report_fault(
        page,
        live_server,
        vehicle_id="LOC-1042",
        component="Traction converter",
        severity="critical",
        description="Converter trips during acceleration above 60 km/h.",
    )
    expect(dashboard.flash).to_have_text("Fault #1 for LOC-1042 was created.")
    expect(dashboard.row(1)).to_contain_text("Traction converter")
    expect(dashboard.open_count).to_have_text("1")
    expect(dashboard.critical_count).to_have_text("1")


def test_form_validation_messages_and_kept_input(page: Page, live_server):
    report_fault(page, live_server, vehicle_id="loc-1", component="Brake", description="short")
    form = NewFaultPage(page)
    expect(form.error_for("vehicle_id")).to_contain_text("LOC-1234")
    expect(form.error_for("severity")).to_be_visible()
    expect(form.error_for("description")).to_be_visible()
    expect(form.error_for("component")).to_have_count(0)
    expect(form.component).to_have_value("Brake")


def test_fault_lifecycle_through_ui(page: Page, live_server):
    dashboard = report_fault(
        page,
        live_server,
        vehicle_id="EMU-207",
        component="Door system",
        severity="medium",
        description="Door 3 left side reports intermittent obstacle detection.",
    )
    dashboard.start_work(1)
    expect(dashboard.status_of(1)).to_have_text("in progress")

    dashboard.close(1)
    expect(dashboard.status_of(1)).to_have_text("closed")
    expect(dashboard.closure_rate).to_have_text(re.compile(r"100\.0\s*%"))
    expect(dashboard.open_count).to_have_text("0")
    expect(page.get_by_test_id("close-1")).to_have_count(0)
