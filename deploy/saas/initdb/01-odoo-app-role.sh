#!/bin/bash
# Create the restricted role Odoo connects with (see the .sql note).
# Runs once inside the db container at first volume initialisation.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<-EOSQL
    CREATE ROLE odoo_app WITH LOGIN NOSUPERUSER NOCREATEDB
        PASSWORD '${ODOO_PG_PASSWORD:?set ODOO_PG_PASSWORD in .env.saas}';
EOSQL
