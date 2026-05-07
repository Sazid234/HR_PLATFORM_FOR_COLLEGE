## HR Verification Reporting System (Flask + SQLite)

### What you get
- **Professional HR SaaS-style dashboard UI**
- **Authentication + RBAC** (Admin / HR Officer / Viewer)
- **Employees**: CRUD + search/filter
- **Verification workflow**: status transitions + mock processing
- **Reports**: generate + view + JSON API
- **Audit logs**: accountability for key actions
- **Test suite**: unit + integration + system tests (ATDD)

### Roles & permissions (RBAC)
- **Admin**: Full access
- **HR Officer**: Manage employees, verifications, and generate reports
- **Viewer**: Read-only access to reports + dashboards (no CRUD)

### Setup (uv)
From the `hr_verification_system/` folder:

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

### Run

```bash
export FLASK_APP=main.py
flask run
```

Open `http://127.0.0.1:5000/login`

### Create an admin user

```bash
export FLASK_APP=main.py
flask init-admin --username admin --email admin@example.com --password "Admin1234!"
```

Then log in using that username/email + password.

### Seed demo data (admin + employees + completed verification + report)

```bash
export FLASK_APP=main.py
flask seed-demo
```

This will create:
- **Admin user**: `admin` / `Admin1234!` (if not already created)
- **HR Officer user**: `Hr123` / `HrOfficer123!`
- **Viewer user**: `viewer` / `Viewer123!`
- **Demo employees** (4 records)
- **1 “Full” verification request** marked as **Completed** with mock check results
- **1 generated report** for the demo employee

### Sign up (UI)
Open `/signup` from the login page.
- You can create **HR Officer** or **Viewer** accounts.
- Admin accounts are intentionally not available via public signup.

### Notes
- External systems (banks, DBS, Home Office, credit agencies) are **mocked** intentionally for academic use.
- SQLite DB file is created at `hr_verification_system/hr_verification.db` by default.
- Configure environment using `.env`:
  - `SECRET_KEY`
  - `DATABASE_URL`
  - `SESSION_TIMEOUT_MINUTES`

### Architecture (high level)
- `app/routes/`: Web + API routes (Blueprints)
- `app/routes/api.py`: Pure JSON endpoints under `/api/*`
- `app/models/`: SQLAlchemy ORM models (SQLite)
- `app/services/`: Mocked external services (credit/bank/home office/DBS)
- `app/utils/`: RBAC, workflow rules, audit logging helpers

### Key endpoints
**Web**
- `GET /login`, `POST /login`, `POST /logout`
- `GET /` dashboard
- `GET /employees` (search/filter), `POST /employees` (Admin/HR only)
- `GET /verifications` (filter), `POST /verifications` (Admin/HR only)
- `POST /verifications/<id>/process` (Admin/HR only)
- `GET /reports` (all roles), `POST /reports/generate` (Admin/HR only)

**JSON API**
- `GET /api/employees` (supports `?q=`)
- `POST /api/employees`
- `GET /api/verifications` (supports `?status=`)
- `PATCH /api/verifications/<id>` (status transition enforcement)
- `GET /api/reports`
- `GET /api/reports/<id>`

### ATDD (Acceptance Test Driven Development)
ATDD means you define **acceptance criteria first** (from the HR/Admin perspective), then implement the feature until those criteria pass. In practice, you maintain multiple test levels so failures are easy to diagnose.

#### 1) Unit testing (Pytest)
**Goal**: Validate small, isolated logic without the web server or real DB workflow.

**What to test in this project**
- Mock services output shape and rules (`mock_credit_check`, `mock_dbs_check`)
- Report formatting logic (`build_report_summary`)
- Any validation helpers you add later

**Example (unit test)**
- See `tests/unit/test_services.py`

#### 2) Integration testing (Pytest)
**Goal**: Test the API routes + database working together (Flask test client + SQLite test DB).

**What to test in this project**
- Create employee (JSON API) → stored in DB → fetch back
- Update/delete endpoints return expected status codes

**Example (integration test)**
- See `tests/integration/test_employees_api.py`

#### 3) System testing (Postman collections)
**Goal**: Validate the full end-to-end workflow exactly like an HR user story.

**Workflow to cover**
- Login as HR/Admin
- Create employee
- Create verification request
- Process verification (mock)
- Generate report
- Retrieve report

**Postman approach**
- Create a collection “HR Verification – System Tests”
- Add requests in order:
  - `POST /login` (form data)
  - `POST /employees` (JSON)
  - `POST /verifications` (JSON)
  - `POST /verifications/{{vr_id}}/process`
  - `POST /reports/generate` (JSON)
  - `GET /api/reports/{{report_id}}`
- Use collection variables to pass IDs between steps:
  - After “Create employee”, set `employee_id`
  - After “Create verification”, set `vr_id`
  - After “Generate report”, set `report_id`

### Run tests (Pytest)
Install dev deps:

```bash
uv pip install -r requirements-dev.txt
```

Run:

```bash
pytest -q
```

### Screenshots (add to GitHub)
Add screenshots to a `docs/screenshots/` folder and embed them here, e.g.:
- Login page
- Dashboard analytics
- Employees table (search/filter)
- Verification workflow (status updates)
- Report detail view

