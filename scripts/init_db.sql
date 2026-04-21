-- =============================================================
-- NHS Appointment Gateway — Database Initialisation Script
-- =============================================================
-- This is the raw SQL version of our models.
-- Alembic handles migrations in production, but this file exists
-- so the schema can be reviewed and understood without Python.
-- Also useful for database administrators who work in pure SQL.
-- =============================================================

-- creating the clinics table first — appointments depend on it
CREATE TABLE IF NOT EXISTS clinics (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(200) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- creating the patients table — appointments depend on it
CREATE TABLE IF NOT EXISTS patients (
    id SERIAL PRIMARY KEY,
    nhs_number VARCHAR(10) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(150),
    postcode VARCHAR(10),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- creating the staff table — login accounts for doctors, admins, receptionists
CREATE TABLE IF NOT EXISTS staff (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'receptionist',
    email VARCHAR(150) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- creating the appointments table — the core of the system
CREATE TABLE IF NOT EXISTS appointments (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    clinic_id INTEGER NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
    appointment_date TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'scheduled',
    notes TEXT,
    appointment_type VARCHAR(50) NOT NULL DEFAULT 'GP',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- creating the audit_logs table — every action is recorded here
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    staff_id INTEGER NOT NULL,
    staff_username VARCHAR(50) NOT NULL,
    action VARCHAR(100) NOT NULL,
    resource VARCHAR(200),
    ip_address VARCHAR(45),
    details TEXT,
    severity VARCHAR(20) NOT NULL DEFAULT 'normal',
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- =============================================================
-- INDEXES — speeding up the queries the dashboard runs most often
-- =============================================================

-- the dashboard filters patients by NHS number constantly
CREATE INDEX IF NOT EXISTS idx_patients_nhs_number ON patients(nhs_number);

-- the dashboard sorts and filters appointments by date
CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date);

-- filtering appointments by patient — used when viewing a patient's history
CREATE INDEX IF NOT EXISTS idx_appointments_patient_id ON appointments(patient_id);

-- filtering appointments by clinic — used on the clinic load chart
CREATE INDEX IF NOT EXISTS idx_appointments_clinic_id ON appointments(clinic_id);

-- the anomaly detector scans audit logs by timestamp range
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);

-- filtering audit logs by staff member — "show me everything user X did"
CREATE INDEX IF NOT EXISTS idx_audit_logs_staff_id ON audit_logs(staff_id);

-- filtering audit logs by action type — "show me all failed logins"
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);

-- searching staff by username during login
CREATE INDEX IF NOT EXISTS idx_staff_username ON staff(username);


-- =============================================================
-- TRIGGER — auto-update the updated_at column on appointments
-- =============================================================
-- whenever a row in the appointments table is changed,
-- this trigger automatically sets updated_at to the current time

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- attaching the trigger to the appointments table
DROP TRIGGER IF EXISTS trigger_appointments_updated_at ON appointments;
CREATE TRIGGER trigger_appointments_updated_at
    BEFORE UPDATE ON appointments
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- attaching the same trigger to the patients table
DROP TRIGGER IF EXISTS trigger_patients_updated_at ON patients;
CREATE TRIGGER trigger_patients_updated_at
    BEFORE UPDATE ON patients
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();


-- =============================================================
-- TRIGGER — auto-archive deleted appointments for audit compliance
-- =============================================================
-- when an appointment is deleted, a copy is saved in the archive table
-- this ensures no data is lost, even after deletion

CREATE TABLE IF NOT EXISTS appointments_archive (
    id INTEGER,
    patient_id INTEGER,
    clinic_id INTEGER,
    appointment_date TIMESTAMPTZ,
    status VARCHAR(20),
    notes TEXT,
    appointment_type VARCHAR(50),
    created_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION archive_deleted_appointment()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO appointments_archive (
        id, patient_id, clinic_id, appointment_date,
        status, notes, appointment_type, created_at, deleted_at
    ) VALUES (
        OLD.id, OLD.patient_id, OLD.clinic_id, OLD.appointment_date,
        OLD.status, OLD.notes, OLD.appointment_type, OLD.created_at, NOW()
    );
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_archive_appointment ON appointments;
CREATE TRIGGER trigger_archive_appointment
    BEFORE DELETE ON appointments
    FOR EACH ROW
    EXECUTE FUNCTION archive_deleted_appointment();


-- =============================================================
-- done — the database is ready
-- =============================================================

-- =============================================================
-- Rule 4 — grant only the minimum CRUD rights to nhs_app
-- =============================================================
-- nhs_app is the runtime application role created by 00_create_app_user.sh
-- granted here: SELECT / INSERT / UPDATE / DELETE on the project tables
-- NOT granted:  CREATE FUNCTION, COPY FROM PROGRAM, DDL, TRUNCATE, SUPERUSER
--
-- a CREATE FUNCTION attack (the exact attack we lived through) is blocked
-- at this layer — even with nhs_app's password an attacker cannot escalate
-- =============================================================

-- granting CRUD on every existing table in the public schema
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO nhs_app;

-- SERIAL primary keys use sequences — the app needs to read/advance them
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO nhs_app;

-- making the same rule apply to any future table the postgres superuser creates
-- without this, an Alembic migration that adds a new table would leave nhs_app locked out
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO nhs_app;

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO nhs_app;
