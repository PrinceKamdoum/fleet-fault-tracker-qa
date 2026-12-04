from playwright.sync_api import Locator, Page


class NewFaultPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.vehicle_id = page.get_by_label("Vehicle ID")
        self.component = page.get_by_label("Component")
        self.severity = page.get_by_label("Severity")
        self.description = page.get_by_label("Description")
        self.submit = page.get_by_test_id("submit-fault")

    def fill(self, vehicle_id: str = "", component: str = "", severity: str = "", description: str = "") -> None:
        self.vehicle_id.fill(vehicle_id)
        self.component.fill(component)
        if severity:
            self.severity.select_option(severity)
        self.description.fill(description)

    def error_for(self, field: str) -> Locator:
        return self.page.get_by_test_id(f"error-{field}")
