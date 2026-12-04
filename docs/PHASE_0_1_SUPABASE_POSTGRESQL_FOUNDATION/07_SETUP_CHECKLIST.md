# Supabase setup checklist

1. The owner has selected the dedicated development project and Session pooler endpoint; confirm the project details privately in Supabase Dashboard.
2. Before migration, inspect database version, schemas, existing tables, API exposure, grants, RLS, network/IP requirements, backup/PITR, and connection limits through an authenticated read-only session.
3. Create separate least-privilege runtime and controlled migration credentials. Do not give the runtime app owner/superuser rights.
4. The ignored `backend/.env.supabase.local` contains a placeholder-based Session pooler URL with `postgresql+psycopg`, `sslmode=verify-full`, and the local root-certificate path. The password was configured privately. The backend does not auto-load this file; it must be imported only into an explicit preflight process.
5. TLS certificate-chain and hostname verification passed with the provided certificate. PostgreSQL authentication and health/version checks remain blocked until psycopg is available in a disposable Python environment.
6. Confirm the Alembic graph has one expected head, then present target inventory, backup evidence, migration SQL summary, and rollback/recovery plan for approval.
7. After explicit migration approval, apply only to the approved target and run schema/data checks. Keep synthetic test data isolated and remove it only from the disposable environment.
8. Data API exposure, actual grants, and RLS are unverified. Confirm Data API is disabled or appropriately grant/RLS constrained before any app data is exposed. Keep all product clients on FastAPI.

No cloud migration or object creation has occurred.