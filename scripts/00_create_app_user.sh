#!/bin/bash
# =============================================================
# Rule 4 — create the limited nhs_app role (runs before init_db.sql)
# =============================================================
# runs once on container first boot — docker-entrypoint-initdb.d picks it up
# the "00_" prefix guarantees this runs before init_db.sql (alphabetical order)
#
# the official postgres image supplies these env vars inside the container:
#   POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB
# docker-compose.yml adds one more: NHS_APP_PASSWORD (from .env)
# =============================================================

set -e  # stop on any error — never leave the DB half-initialised

psql -v ON_ERROR_STOP=1 \
     --username "$POSTGRES_USER" \
     --dbname "$POSTGRES_DB" <<EOSQL
    -- creating the limited application role
    -- LOGIN needed so the app can actually authenticate
    -- NOSUPERUSER / NOCREATE* block role-based privilege escalation
    CREATE ROLE nhs_app WITH LOGIN
        NOSUPERUSER
        NOCREATEDB
        NOCREATEROLE
        NOREPLICATION
        NOINHERIT
        PASSWORD '${NHS_APP_PASSWORD}';

    -- revoking default PUBLIC access — defence in depth
    REVOKE ALL ON DATABASE ${POSTGRES_DB} FROM PUBLIC;
    REVOKE ALL ON SCHEMA public FROM PUBLIC;

    -- granting only the minimum the app needs at DB/schema level
    GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO nhs_app;
    GRANT USAGE ON SCHEMA public TO nhs_app;
EOSQL

echo "[init] nhs_app role created — waiting for init_db.sql to add table grants"
