# Cloud database security and access

## Preflight status (2026-12-04)

TLS transport to the supplied Session pooler was verified with certificate and hostname checking. No PostgreSQL authentication or catalog query completed because the psycopg binary wheel could not be downloaded. Database grants, RLS policies, and Data API exposure remain unknown; do not infer they are disabled.

- Keep all clients on FastAPI. Do not expose a PostgreSQL URL, Supabase service-role key, database password, or elevated API key in Flutter, Admin Web, the Parent PWA, or the public site.
- Keep FastAPI JWT verification, role checks, and organization scoping as the application authorization boundary. Do not switch to Supabase Auth or infer tenant access from client claims.
- Before enabling Supabase Data API access, inspect exposed schemas, grants, default privileges, and RLS. The current SQLAlchemy models do not declare PostgreSQL RLS policies. If clients do not need Data API access, disable it or ensure no client role can read/write application tables. If it is enabled, revoke unintended grants and add reviewed RLS policies before exposing any table. RLS with no policies denies access; policies must not replace FastAPI role and tenant checks.
- Use a least-privileged runtime role for application DML and a separately controlled migration role for DDL. Do not run the web app as a database owner/superuser. Scope the runtime role to required application schema objects only.
- Require TLS for non-loopback PostgreSQL at URL parsing. Prefer certificate and hostname verification (`verify-full`) where available; `require` only guarantees encrypted transport.
- Rotate/revoke credentials through the provider if exposed. Keep secret values out of logs, exception text, screenshots, reports, and Git.
- Choose Direct or Session pooler for the persistent SQLAlchemy backend; migrations use Direct. Transaction pooler mode has session/prepared-statement limitations and is not the supported default here.

Actual Supabase role grants, Data API exposure, and RLS state remain unknown because authenticated catalog inspection did not complete.
