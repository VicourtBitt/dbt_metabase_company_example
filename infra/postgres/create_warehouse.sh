#!/bin/bash
# Runs once, when the Postgres volume is first created: adds the serving
# database ("warehouse") that receives the marts and that Metabase reads.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
CREATE USER ${WAREHOUSE_USER} WITH PASSWORD '${WAREHOUSE_PASSWORD}';
CREATE DATABASE ${WAREHOUSE_DB} OWNER ${WAREHOUSE_USER};
SQL
