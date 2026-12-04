# PostgreSQL validation results

Status: **read-only preflight not run**. The owner identified the dedicated development project and Session pooler, but the private password and provider root certificate have not been configured. No Supabase connection has been attempted. No schema, role, grant, Data API, or RLS state is known yet.

Environment blockers: the current global interpreter is Python 3.14.4; CI uses Python 3.11; the Python 3.11 interpreter is unavailable through `py -0p`; `psycopg` is declared in requirements but not installed in the global environment. No local PostgreSQL client, `pg_isready`, or Docker runtime was available. The isolated SQLite suite passed; it does not validate PostgreSQL behavior.

After the private configuration is confirmed, the first Supabase operation is a read-only session-pooler preflight: DNS/network check, TLS and certificate/hostname verification, server/database/current-user metadata, then schema/table/revision/role/grant/RLS inspection. Do not run Alembic or create any database object during that preflight.

Migration testing requires a separate disposable PostgreSQL database/instance. If one is unavailable, the safe alternative is to provision a disposable local PostgreSQL 17/18 instance or another isolated PostgreSQL target, validate there, and leave `govan-dev` untouched until the migration plan is reviewed and explicitly approved.

Known PostgreSQL-specific risks include the application-level duplicate booking race, enum and partial-index DDL requiring live validation, row-lock behavior, and connection-pool capacity across replicas.