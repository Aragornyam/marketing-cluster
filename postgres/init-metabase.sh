#!/bin/sh
set -eu

if [ "${MB_DB_DBNAME}" = "${POSTGRES_DB}" ]; then
  echo "Metabase application database matches POSTGRES_DB; no separate database is needed."
  exit 0
fi

psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER}" --dbname "${POSTGRES_DB}" \
  --set=metabase_db="${MB_DB_DBNAME}" <<'SQL'
SELECT format('CREATE DATABASE %I', :'metabase_db')
WHERE NOT EXISTS (
  SELECT 1 FROM pg_database WHERE datname = :'metabase_db'
)
\gexec
SQL
