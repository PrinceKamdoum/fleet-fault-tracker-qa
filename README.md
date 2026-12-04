# Fleet Fault Tracker – Test Automation Showcase

[![CI](https://github.com/PrinceKamdoum/fleet-fault-tracker-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/PrinceKamdoum/fleet-fault-tracker-qa/actions/workflows/ci.yml)

A small web application for reporting and tracking technical faults on rail vehicles, built as a **system under test**
to demonstrate a complete, automated test approach: unit tests, API tests, browser end-to-end tests,
a coverage gate and a CI pipeline on GitHub Actions.

![Dashboard](docs/dashboard.png)

## What the application does
- Report a fault for a vehicle (ID, component, severity, description) via web form or REST API
- Move a fault through a status workflow: `open → in_progress → closed` (closed is final)
- Dashboard with KPIs: open faults, critical open faults, closure rate and **MTTR** (mean time to repair)

Tech: Python, Flask, SQLite.

## Test approach

| Level | Tool | What is checked | Folder |
|---|---|---|---|
| Unit | pytest | Validation rules, status workflow, KPI calculations | `tests/unit` |
| API / integration | pytest + Flask test client | Status codes, JSON contract, filters, error handling, HTML pages | `tests/api` |
| End-to-end (UI) | Playwright (Chromium) + Page Object Model | Real user flows in a browser | `tests/e2e` |
| Static analysis | Ruff | Lint and formatting | whole repo |

Test design techniques used (ISTQB terms):
- **Equivalence partitioning** and **boundary value analysis** for the input validation (vehicle ID pattern, description length 9/10/11 and 499/500/501 characters)
- **State transition testing**: every pair of statuses is tested, valid and invalid
- **Negative testing**: malformed JSON, unknown filters, unknown IDs, forbidden transitions (HTTP 400/404/409/422)
- **Test isolation**: every test gets a fresh in-memory database

See [docs/test-plan.md](docs/test-plan.md) for scope, risks, entry/exit criteria and the requirement-to-test traceability.

## CI pipeline
Each push runs three jobs on GitHub Actions:
1. **lint**: Ruff check and format check
2. **unit-and-api**: on Python 3.11, 3.12 and 3.13, with a **90 % coverage gate** and JUnit reports
3. **e2e**: Playwright browser tests in headless Chromium; HTML report, plus trace and screenshot when a test fails, uploaded as artifacts

## Run it locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
playwright install chromium

python -m app                       # start the demo app on http://127.0.0.1:5000 (with demo data)
pytest -m "unit or api" --cov       # fast tests with coverage
pytest -m e2e --browser chromium    # browser tests
pytest -m e2e --headed --slowmo 500 # watch the browser tests run
```

## Project structure
```
app/            application (domain rules, SQLite repository, Flask routes, templates)
tests/unit/     business-rule tests
tests/api/      HTTP-level tests
tests/e2e/      Playwright tests and page objects (tests/e2e/pages)
docs/           test plan and screenshot
.github/        CI workflow
```

## Author
Prince Junior Kamdoum, B.Sc. Informationstechnik (DHBW Mannheim).
