# Test plan – Fleet Fault Tracker

## 1. Scope
In scope: fault reporting (form and API), input validation, status workflow, KPI calculation, dashboard.
Out of scope: authentication, performance and load, multi-user concurrency, browsers other than Chromium.

## 2. Requirements and traceability

| ID | Requirement | Tests |
|---|---|---|
| R1 | Vehicle ID must match `AAA-1234` (2-4 capital letters, dash, 3-5 digits) | `unit/test_validation.py::test_vehicle_id_*`, `e2e::test_form_validation_messages_and_kept_input` |
| R2 | Description must have 10-500 characters (whitespace not counted) | `unit/test_validation.py::test_description_*` |
| R3 | Severity is one of low/medium/high/critical, case-insensitive | `unit/test_validation.py::test_severity_*`, `api::test_create_normalises_input` |
| R4 | Status workflow open → in_progress → closed; closed is final | `unit/test_status_workflow.py`, `api::test_full_lifecycle_open_to_closed`, `api::test_reopening_closed_fault_returns_409`, `e2e::test_fault_lifecycle_through_ui` |
| R5 | KPIs: open, critical open, closure rate, MTTR over closed faults only | `unit/test_kpis.py`, `api::test_kpis_endpoint_reflects_changes`, `e2e::test_report_fault_updates_table_and_kpis` |
| R6 | API returns correct status codes (201/400/404/409/422) and a stable JSON contract | `api/test_faults_api.py` |
| R7 | Invalid form input shows field errors and keeps the user's input | `api/test_html_routes.py::test_form_shows_errors_and_keeps_input`, `e2e::test_form_validation_messages_and_kept_input` |

## 3. Test levels and techniques
- Unit: equivalence partitioning, boundary value analysis, state transition testing (all 9 status pairs)
- API/integration: positive and negative cases per endpoint, contract check of the JSON fields
- End-to-end: the most important user journeys only (test pyramid: many fast tests, few slow ones)

## 4. Risks and how they are covered
| Risk | Impact | Mitigation |
|---|---|---|
| Wrong KPI (e.g. MTTR including open faults) leads to wrong maintenance decisions | High | Dedicated unit tests per KPI incl. empty fleet and rounding |
| A closed fault gets reopened by mistake | High | State transition tests on unit, API and UI level |
| Bad input data in the database | Medium | Boundary tests on every validated field, server-side validation for form and API |
| Flaky browser tests | Medium | Stable `data-testid` selectors, Playwright auto-waiting, fresh server per test |

## 5. Entry and exit criteria
- Entry: code passes Ruff lint and format check.
- Exit: all tests green on Python 3.11-3.13, statement and branch coverage ≥ 90 %, no open critical defects.

## 6. Environment
GitHub Actions `ubuntu-latest`, Python 3.11/3.12/3.13, headless Chromium (Playwright). Locally macOS or Linux.
