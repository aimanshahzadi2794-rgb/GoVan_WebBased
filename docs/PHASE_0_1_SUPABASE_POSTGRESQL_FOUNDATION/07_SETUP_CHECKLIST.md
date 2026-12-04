# Supabase setup checklist

1. Create/select the intended non-production Supabase project and keep its identifier private in reports where appropriate.
2. In the dashboard, inspect database version, schemas, existing tables, API exposure, grants, RLS, network/IP requirements, backup/PITR, and connection limits.
3. Create separate least-privilege runtime and controlled migration credentials. Do not give the runtime app owner/superuser rights.
4. Configure a private ignored `backend/.env` with the dashboard-provided Direct or Session pooler URL and `sslmode=require` (prefer `verify-full` with CA validation). Keep URL only on server side.
5. Confirm backend startup uses `postgresql+psycopg` without printing the URL. Validate health endpoints without state changes.
6. Confirm the Alembic graph has one expected head, then present target inventory, backup evidence, migration SQL summary, and rollback/recovery plan for approval.
7. After explicit migration approval, apply only to the approved target and run schema/data checks. Keep synthetic test data isolated and remove it only from the disposable environment.
8. Verify Data API access is disabled or appropriately grant/RLS constrained. Confirm all product clients still use FastAPI.

This checklist is preparatory. No project selection, credential configuration, target inspection, or cloud migration has occurred.
