# NHS Appointment Gateway

A secure NHS-style appointment management system with real-time security monitoring. Built to demonstrate enterprise-grade SQL database administration, API design, cyber security principles, and infrastructure skills.

Inspired by TPP's SystmOne and its national FHIR API integrations for NHS appointment booking.

## What It Does

This system manages patient appointments across multiple clinics while monitoring every action for security threats. A FastAPI REST API handles all data operations. A Streamlit dashboard visualises appointment metrics and security alerts. Every request is logged, and an anomaly detector flags suspicious activity like out-of-hours access and brute force login attempts.

## Tech Stack

- **Backend:** Python 3.11, FastAPI, SQLAlchemy ORM, Alembic migrations
- **Database:** PostgreSQL (normalised schema, indexed, triggers, ACID-compliant)
- **Authentication:** JWT (HS256) with bcrypt password hashing
- **Authorisation:** Role-Based Access Control (admin, doctor, receptionist)
- **Security:** Rate limiting (slowapi), audit logging, anomaly detection, SQL injection prevention
- **Dashboard:** Streamlit with Plotly charts
- **Infrastructure:** Docker, Docker Compose, structured JSON logging
- **Testing:** pytest with coverage measurement
- **Code Quality:** Type-hinted, Ruff-linted, Pydantic-validated

## System Architecture

```
[Browser / Dashboard]
        |
        v
[Streamlit Frontend]  ---->  [FastAPI REST API]
                                    |
                            [Audit Middleware]  ---->  logs every request
                                    |
                            [JWT Auth + RBAC]  ---->  verifies identity and role
                                    |
                            [Service Layer]  ---->  business logic
                                    |
                            [SQLAlchemy ORM]  ---->  parameterised queries
                                    |
                            [PostgreSQL]  ---->  5 normalised tables + triggers
```

## Database Schema

Five normalised tables with foreign key relationships, indexes on high-traffic columns, and triggers for automatic timestamp updates and deletion archiving.

- **patients** — pseudonymised NHS records (GDPR-compliant)
- **clinics** — hospital departments
- **staff** — login accounts with hashed passwords and roles
- **appointments** — links patients to clinics with date, status, and type
- **audit_logs** — every action recorded with timestamp, IP, severity

## API Endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| POST | /auth/login | Public | Log in and receive JWT token |
| GET | /patients | Admin, Doctor | List patients (paginated, searchable) |
| POST | /patients | Admin, Doctor | Create a new patient |
| GET | /appointments | All roles | List appointments (filtered, paginated) |
| POST | /appointments | Admin, Receptionist | Book an appointment |
| PATCH | /appointments/{id}/cancel | Admin, Receptionist | Cancel an appointment |
| GET | /appointments/stats | Admin, Doctor | Dashboard statistics |
| GET | /audit/logs | Admin only | View audit log entries |
| POST | /audit/scan | Admin only | Run anomaly detection scan |
| GET | /docs | Public | Swagger API documentation |

## Security Features

- **JWT Authentication** — stateless token-based auth with configurable expiry
- **RBAC** — three roles with strict permission boundaries
- **Rate Limiting** — prevents brute force and DoS attacks (10 login attempts/min, 30 requests/min)
- **Audit Logging** — every API request automatically logged by middleware
- **Anomaly Detection** — three rules: out-of-hours access, high-volume queries, failed login bursts
- **SQL Injection Prevention** — SQLAlchemy parameterised queries, Pydantic input validation
- **Secret Management** — all secrets in .env file, never hardcoded
- **Password Hashing** — bcrypt with automatic salting

## How to Run

### Option 1: Docker (recommended)

```bash
docker-compose up --build
```

This starts PostgreSQL, the API (port 8000), and the dashboard (port 8501).

### Option 2: Manual setup

```bash
# install dependencies
pip install -r requirements.txt

# start PostgreSQL and create the database
# then update DATABASE_URL in .env

# run database migrations
alembic upgrade head

# seed test data
python -m scripts.seed_data

# start the API server
uvicorn app.main:app --reload --port 8000

# start the dashboard (in a separate terminal)
streamlit run dashboard/app.py
```

### Demo Credentials

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | Admin |
| dr.jones | doctor123 | Doctor |
| receptionist1 | reception123 | Receptionist |

## Running Tests

```bash
pytest tests/ -v --tb=short
```

## Project Traits

This project demonstrates the following engineering practices:

**Security:** RBAC-enabled, Authentication-protected, Authorisation-enforced, Audit-logged, SQL-injection-proof, Input-sanitised, Secret-managed, OWASP-aware

**Data Management:** Normalised, Indexed, ACID-compliant, GDPR-compliant, Anonymised/Pseudonymised, Data-validated, Migration-safe

**Infrastructure:** Containerised, Version-controlled, Multi-environment, Auto-restarting

**Testing:** Unit-tested, Integration-tested, Coverage-measured, Adversarially-tested

**Logging:** Structured-logged (JSON), Traceable, Alertable, Error-tracked

**API Design:** RESTful, Swagger/OpenAPI documented, Pydantic-validated, Paginated, Throttled

**Code Quality:** Maintainable, Error-handled, Type-hinted, Linted, DRY

**Compliance:** GDPR-aware, Auditable, HIPAA-aware, Data-retention-managed

**Documentation:** README-complete, Auto-documented (Swagger), Runbook-equipped

**Professional:** Production-grade, Demo-ready, Interview-defensible
