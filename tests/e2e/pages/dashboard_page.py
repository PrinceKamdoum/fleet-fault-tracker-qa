from playwright.sync_api import Locator, Page


class DashboardPage:
    """Page object for the dashboard: hides selectors from the test code."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url
        self.flash = page.get_by_test_id("flash")
        self.empty_state = page.get_by_test_id("empty-state")
        self.open_count = page.get_by_test_id("kpi-open")
        self.critical_count = page.get_by_test_id("kpi-critical")
        self.closure_rate = page.get_by_test_id("kpi-closure")

    def open(self) -> "DashboardPage":
        self.page.goto(self.base_url + "/")
        return self

    def go_to_new_fault(self) -> None:
        self.page.get_by_test_id("nav-new-fault").click()

    def row(self, fault_id: int) -> Locator:
        return self.page.get_by_test_id(f"fault-row-{fault_id}")

    def status_of(self, fault_id: int) -> Locator:
        return self.page.get_by_test_id(f"status-{fault_id}")

    def start_work(self, fault_id: int) -> None:
        self.page.get_by_test_id(f"start-{fault_id}").click()

    def close(self, fault_id: int) -> None:
        self.page.get_by_test_id(f"close-{fault_id}").click()
