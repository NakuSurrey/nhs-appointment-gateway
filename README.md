<div align="center">

# NHS Appointment Gateway

### Secure NHS-Style Appointment Management & Real-Time Security Monitoring

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![Tests](https://img.shields.io/badge/Tests-37%20Passing-brightgreen?logo=pytest&logoColor=white)](tests/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code Style](https://img.shields.io/badge/Code%20Style-Ruff-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)

---

Built to demonstrate enterprise-grade **SQL database administration**, **API design**, **cyber security principles**, and **infrastructure skills** — inspired by [TPP's SystmOne](https://tpp-uk.com) and its national FHIR API integrations for NHS appointment booking.

</div>

---

## Live Demo

> **Try it now** — no installation needed:
>
> - **API + Swagger Docs:** [http://46.225.208.197:8001/docs](http://46.225.208.197:8001/docs)
> - **Dashboard:** [http://46.225.208.197:8501](http://46.225.208.197:8501)
>
> _Hosted on a Hetzner Cloud VPS (Nuremberg, Germany) — always on, no cold starts._

**Demo Credentials:**

| Username | Password | Role |
|----------|----------|------|
| `admin` | `admin123` | Admin — full access to all endpoints |
| `dr.jones` | `doctor123` | Doctor — view patients and appointments |
| `receptionist1` | `reception123` | Receptionist — book and cancel appointments |

---

## Screenshots

<div align="center">

| Swagger API Docs | Streamlit Dashboard |
|:-:|:-:|
| ![Swagger Docs](assets/swagger-docs.png) | ![Dashboard](assets/dashboard-metrics.png) |

| Security Alerts Panel | Test Suite (37 Passing) |
|:-:|:-:|
| ![Security Alerts](assets/security-alerts.png) | ![Tests](assets/tests-passing.png) |

</div>

---

## What It Does

This system manages patient appointments across multiple NHS clinics while monitoring every action for security threats in real time.

A **FastAPI REST API** handles all data operations. A **Streamlit dashboard** visualises appointment metrics and security alerts. Every request is logged automatically, and an **anomaly detector** flags suspicious activity — out-of-hours access, brute force login attempts, and high-volume data queries.

---

## System Architecture

```mermaid
flowchart TB
    subgraph CLIENT ["Client Layer"]
        Browser["Browser"]
        Dashboard["Streamlit Dashboard\n(Port 8501)"]
    end

    subgraph API ["API Layer — FastAPI (Port 8000)"]
        RL["Rate Limiter\n10 login/min · 30 req/min"]
        MW["Audit Middleware\nLogs every request automatically"]
        AUTH["JWT Authentication\nHS256 signed tokens"]
        RBAC["Role-Based Access Control\nAdmin · Doctor · Receptionist"]
        SVC["Service Layer\nBusiness logic"]
        SWAGGER["Swagger Docs\n/docs endpoint"]
    end

    subgraph SECURITY ["Security Layer"]
        AD["Anomaly Detector"]
        AD1["Rule 1: Out-of-hours access"]
        AD2["Rule 2: High-volume queries"]
        AD3["Rule 3: Failed login bursts"]
    end

    subgraph DB ["Database Layer — PostgreSQL"]
        ORM["SQLAlchemy ORM\nParameterised queries"]
        ALB["Alembic Migrations"]
        TBL["5 Normalised Tables\npatients · clinics · staff\nappointments · audit_logs"]
        TRG["Triggers\nupdated_at · deletion archive"]
        IDX["8 Indexes\nhigh-traffic columns"]
    end

    Browser --> Dashboard
    Dashboard -->|"HTTP + JWT"| RL
    Browser -->|"Direct API calls"| RL
    RL --> MW
    MW --> AUTH
    AUTH --> RBAC
    RBAC --> SVC
    SVC --> ORM
    ORM --> TBL
    MW -->|"logs every request"| TBL
    AD --> AD1 & AD2 & AD3
    AD -->|"scans audit_logs"| TBL

    style CLIENT fill:#e3f2fd,stroke:#1565c0,color:#000
    style API fill:#e8f5e9,stroke:#2e7d32,color:#000
    style SECURITY fill:#fff3e0,stroke:#e65100,color:#000
    style DB fill:#fce4ec,stroke:#c62828,color:#000
```

---

## Database Schema

```mermaid
erDiagram
    PATIENTS ||--o{ APPOINTMENTS : "has"
    CLINICS ||--o{ APPOINTMENTS : "hosts"
    STAFF ||--o{ AUDIT_LOGS : "generates"

    PATIENTS {
        int id PK
        string nhs_number UK
        string first_name
        string last_name
        date date_of_birth
        string phone
        timestamp created_at
    }

    CLINICS {
        int id PK
        string name UK
        string department
        string location
    }

    STAFF {
        int id PK
        string username UK
        string password_hash
        string role
        boolean is_active
        timestamp created_at
    }

    APPOINTMENTS {
        int id PK
        int patient_id FK
        int clinic_id FK
        datetime appointment_date
        string status
        string type
        string notes
        timestamp created_at
        timestamp updated_at
    }

    AUDIT_LOGS {
        int id PK
        int staff_id FK
        string action
        string resource
        string ip_address
        string severity
        timestamp created_at
    }
```

---

## API Endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| `POST` | `/auth/login` | Public | Log in and receive JWT token |
| `GET` | `/patients` | Admin, Doctor | List patients (paginated, searchable) |
| `POST` | `/patients` | Admin, Doctor | Create a new patient |
| `GET` | `/appointments` | All roles | List appointments (filtered, paginated) |
| `POST` | `/appointments` | Admin, Receptionist | Book a new appointment |
| `PATCH` | `/appointments/{id}/cancel` | Admin, Receptionist | Cancel an appointment |
| `GET` | `/appointments/stats` | Admin, Doctor | Dashboard statistics |
| `GET` | `/audit/logs` | Admin only | View audit log entries |
| `POST` | `/audit/scan` | Admin only | Run anomaly detection scan |
| `GET` | `/health` | Public | Health check for Docker |
| `GET` | `/docs` | Public | Interactive Swagger documentation |

---

## Security Features

**Authentication & Authorisation** — JWT tokens (HS256) with bcrypt password hashing. Three roles with strict permission boundaries enforced at every endpoint. A receptionist cannot view patient records. A doctor cannot delete appointments.

**Audit Logging** — Middleware automatically intercepts every API request and logs the staff ID, action, IP address, timestamp, and severity level. No request goes unrecorded.

**Anomaly Detection** — Three detection rules scan the audit log: out-of-hours access (18:00–08:00), high-volume queries (more than 50 in 10 minutes), and failed login bursts (more than 5 in 5 minutes). Each rule generates a WARNING or CRITICAL alert.

**SQL Injection Prevention** — SQLAlchemy parameterised queries and Pydantic input validation. The test suite includes adversarial tests that attempt SQL injection through search fields and login forms.

**Rate Limiting** — 10 login attempts per minute, 30 general requests per minute per IP. Prevents brute force attacks and denial of service.

**Secret Management** — All secrets stored in `.env` file, loaded via pydantic-settings. Never hardcoded. `.gitignore` blocks `.env` from being pushed.

---

## Security Hardening (Phase 5)

This project survived a real-world attack in April 2026 — a Monero cryptominer dropped via a `CREATE FUNCTION` path on the Postgres superuser. Phase 5 closes every path the attacker used and adds defence in depth. Ten hardening rules were applied:

| # | Rule | Where it lives |
|---|------|----------------|
| 1 | Cloud firewall locked to 22 / 8001 / 8501 + ICMP — everything else denied | Hetzner Cloud Firewall + `ufw` on the VPS |
| 2 | Database port removed from `docker-compose.yml` — Postgres is only reachable on the docker network | `docker-compose.yml` (no `ports:` on `db`) |
| 3 | 40-character random passwords loaded from `.env` — never hardcoded | `.env`, `.env.example`, `docker-compose.yml` |
| 4 | Split database users — `postgres` for admin only, `nhs_app` for the running app with CRUD rights and nothing else | `scripts/00_create_app_user.sh`, `scripts/init_db.sql` |
| 5 | `/tmp` inside the db container is `tmpfs` with `noexec,nosuid` — any dropped binary cannot execute | `docker-compose.yml` |
| 6 | CPU and memory caps on every service — limits the blast radius of any compromise | `docker-compose.yml` |
| 7 | Pinned `pg_hba.conf` forces `scram-sha-256`, denies every source outside the docker subnet, and logs every connect | `scripts/pg_hba.conf`, `scripts/postgresql.conf` |
| 8 | `restart: unless-stopped` on every service — respects manual stop during incident response | `docker-compose.yml` |
| 9 | `nmap` verification from outside before every push — confirms only the three expected ports are open | ops checklist |
| 10 | Monthly review protocol — scan cloud firewall, UFW, Postgres logs, and run `nmap` once per month | see "Monthly Security Review" below |

### Why the CREATE FUNCTION attack cannot happen again

The original attack abused the `postgres` superuser to create a C-language function that called `libc`'s `system()` from SQL. Four layers now block that exact path:

1. The api no longer connects as `postgres` — it uses `nhs_app`.
2. `nhs_app` has `NOSUPERUSER NOCREATEDB NOCREATEROLE`. `CREATE FUNCTION LANGUAGE 'c'` requires superuser — the request is refused at parse time.
3. `pg_hba.conf` rejects every connection that is not on the docker internal network.
4. Even if somehow a binary was dropped in `/tmp` inside the container, `tmpfs noexec` prevents it from running.

### Monthly Security Review

Once per month, run the full check:

```bash
# 1. confirm only expected ports are open (run from outside the VPS)
nmap -Pn -p 1-10000 <vps_ip>

# 2. confirm UFW is still enabled and tight
ssh <vps>
sudo ufw status verbose

# 3. confirm no db port leaked into docker-compose
grep -A2 "ports:" docker-compose.yml

# 4. scan Postgres logs for unexpected DDL or repeated auth failures
docker exec nhs-db psql -U postgres -d nhs_appointments -c \
  "SELECT count(*) FROM pg_stat_activity WHERE state = 'active';"
docker logs nhs-db --since 30d | grep -iE "fatal|create function|copy.*program"

# 5. rotate POSTGRES_PASSWORD, SECRET_KEY, NHS_APP_PASSWORD if any anomaly found
```

---

## How to Run

### Option 1: Docker (recommended — one command)

```bash
git clone https://github.com/NakuSurrey/nhs-appointment-gateway.git
cd nhs-appointment-gateway
docker-compose up --build
```

This starts three services: PostgreSQL (internal only — no host port), the API (port 8001), and the dashboard (port 8501). Note that Phase 5 hardening removes the host-side database port — Postgres is reachable only on the docker network.

Copy `.env.example` to `.env` and fill in real values before the first `docker-compose up` — the compose file refuses to start without `POSTGRES_PASSWORD`, `NHS_APP_PASSWORD`, and `SECRET_KEY`.

Open `http://localhost:8001/docs` for the API docs, or `http://localhost:8501` for the dashboard.

### Option 2: Manual setup

```bash
# install dependencies
pip install -r requirements.txt

# start PostgreSQL and create the database
# then set DATABASE_URL in a new .env file (see .env.example)

# run database migrations
alembic upgrade head

# seed test data (creates demo users, patients, clinics, appointments)
python -m scripts.seed_data

# start the API server
uvicorn app.main:app --reload --port 8001

# start the dashboard (separate terminal)
streamlit run dashboard/app.py
```

---

## Running Tests

```bash
pytest tests/ -v --tb=short
```

**37 tests** covering authentication, RBAC, CRUD operations, audit logging, anomaly detection, SQL injection prevention, and input validation.

```
tests/test_auth.py         —  9 tests (login, tokens, validation, role checks)
tests/test_appointments.py — 10 tests (CRUD, filters, stats, RBAC, cancel logic)
tests/test_audit.py        —  7 tests (logging, admin-only access, scan, stats)
tests/test_security.py     — 11 tests (SQL injection, RBAC, input validation, anomaly detection)
```

---

## Project Structure

```
nhs-appointment-gateway/
├── app/
│   ├── main.py                  — FastAPI application entry point, CORS, routes
│   ├── config.py                — environment variable loading with pydantic-settings
│   ├── database.py              — SQLAlchemy engine, session factory, base model
│   ├── logging_config.py        — structured JSON logging setup
│   ├── models/                  — SQLAlchemy ORM models (database tables)
│   │   ├── patient.py           — patients table with NHS number validation
│   │   ├── clinic.py            — clinics table with departments
│   │   ├── staff.py             — staff table with hashed passwords and roles
│   │   ├── appointment.py       — appointments table with status and type
│   │   └── audit_log.py         — audit_logs table with severity levels
│   ├── schemas/                 — Pydantic validation models (request/response shapes)
│   │   ├── auth.py              — login request and token response schemas
│   │   ├── patient.py           — patient create/read schemas with NHS number regex
│   │   ├── appointment.py       — appointment create/read/stats schemas
│   │   └── audit.py             — audit log and anomaly scan result schemas
│   ├── routers/                 — API endpoint handlers (grouped by feature)
│   │   ├── auth.py              — POST /auth/login
│   │   ├── patients.py          — GET/POST /patients
│   │   ├── appointments.py      — GET/POST/PATCH /appointments
│   │   └── audit.py             — GET /audit/logs, POST /audit/scan
│   ├── services/                — business logic layer (keeps routers thin)
│   │   ├── auth_service.py      — password verification, token creation
│   │   ├── appointment_service.py — booking, cancellation, stats queries
│   │   └── audit_service.py     — log writing, anomaly scanning
│   ├── security/                — security utilities
│   │   ├── jwt_handler.py       — JWT token creation and decoding
│   │   ├── rbac.py              — role-checking dependency injection
│   │   ├── rate_limiter.py      — slowapi rate limit configuration
│   │   └── anomaly_detector.py  — three-rule threat detection engine
│   └── middleware/
│       └── audit_middleware.py   — auto-logs every HTTP request to the database
├── dashboard/
│   └── app.py                   — Streamlit dashboard (login, metrics, charts, alerts)
├── scripts/
│   ├── init_db.sql              — raw SQL for triggers, indexes, archive table
│   └── seed_data.py             — generates realistic fake data with Faker
├── alembic/                     — database migration tracking
│   ├── env.py                   — migration environment configuration
│   └── script.py.mako           — migration file template
├── tests/
│   ├── conftest.py              — shared fixtures (test DB, client, auth headers)
│   ├── test_auth.py             — 9 authentication tests
│   ├── test_appointments.py     — 10 appointment CRUD tests
│   ├── test_audit.py            — 7 audit logging tests
│   └── test_security.py         — 11 security and adversarial tests
├── assets/                      — screenshots and demo media
├── Dockerfile                   — API container image (Python 3.11-slim)
├── docker-compose.yml           — 3-service orchestration (DB + API + Dashboard)
├── render.yaml                  — one-click deploy to Render cloud
├── requirements.txt             — Python dependencies
├── alembic.ini                  — Alembic configuration
├── .env.example                 — environment variable template
├── .gitignore                   — blocks docs/, .env, __pycache__/ from git
└── README.md                    — this file
```

---

## Engineering Practices

| Category | Traits |
|----------|--------|
| **Security** | RBAC-enabled · Authentication-protected · Authorisation-enforced · Audit-logged · SQL-injection-proof · Input-sanitised · Secret-managed · OWASP-aware |
| **Data** | Normalised · Indexed · ACID-compliant · GDPR-compliant · Anonymised/Pseudonymised · Data-validated · Migration-safe · Data-retention-managed |
| **Infrastructure** | Containerised · Version-controlled · Multi-environment · Auto-restarting · Persistent |
| **Testing** | Unit-tested · Integration-tested · Coverage-measured · Adversarially-tested |
| **Logging** | Structured-logged (JSON) · Traceable · Alertable · Error-tracked |
| **API Design** | RESTful · Swagger/OpenAPI documented · Pydantic-validated · Paginated · Throttled |
| **Code Quality** | Maintainable · Error-handled · Type-hinted · Linted · DRY |
| **Compliance** | GDPR-aware · Auditable · HIPAA-aware |

---

## Deploy Your Own

### One-click deploy to Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/NakuSurrey/nhs-appointment-gateway)

Or manually: push to GitHub, connect the repo in [Render Dashboard](https://dashboard.render.com), and the `render.yaml` handles the rest.

---

<div align="center">

Built by [NakuSurrey](https://github.com/NakuSurrey) — targeting the TPP Technical Engineer Placement Year.

</div>
