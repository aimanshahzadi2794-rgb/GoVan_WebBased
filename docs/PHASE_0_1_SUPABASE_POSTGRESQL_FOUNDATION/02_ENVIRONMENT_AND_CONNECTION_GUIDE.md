# Environment and connection guide

## Local SQLite (default)

GoVan reads `DATABASE_URL` from the process environment. Without that variable it defaults to `sqlite:///.../backend/govan.db`. The backend does not call `load_dotenv()`; a `.env` file is not loaded automatically. Tests create temporary SQLite databases and must not inherit the Supabase URL.

## Private Supabase integration configuration

Use the ignored file `backend/.env.supabase.local` for the one-time read-only integration preflight. It is not loaded by normal application startup or tests. The only connection variable to edit is `DATABASE_URL`; the prepared file uses the project-provided Session pooler endpoint and SQLAlchemy's `postgresql+psycopg` driver prefix. Keep the database password in that file only. Percent-encode reserved password characters such as `@`, `:`, `/`, `?`, `#`, `%`, and `&` before inserting it in the URL.

Before use, download the project's database root certificate from Supabase Database settings and place it at the local path referenced by `sslrootcert` in the private file. Use `sslmode=verify-full` to encrypt and verify the server certificate/hostname. `sslmode=require` encrypts but does not verify server identity. Supabase documents this distinction in [Connect to your database](https://supabase.com/docs/guides/database/connecting-to-postgres).

The private configuration is activated only in a dedicated preflight process after the owner confirms the password has been configured. Do not export it in a regular development shell, add it to launch scripts, or use it for normal tests. SQLite remains the default.

The backend uses a persistent SQLAlchemy pool. Supabase recommends Direct connections for migrations; Session pooler is appropriate for a persistent backend where direct network access is unavailable. Do not use Transaction pooler for this SQLAlchemy/Alembic workflow. See [Supabase connection guidance](https://supabase.com/docs/guides/database/connecting-to-postgres).

## Driver and Python environment

`backend/requirements.txt` already declares `psycopg[binary]>=3.2,<4`, and `database.py` normalizes standard PostgreSQL URLs to `postgresql+psycopg`. The local global Python is 3.14.4 and has no installed `psycopg`; the CI workflow uses Python 3.11. Psycopg 3 currently supports Python 3.10–3.15 ([official install guidance](https://www.psycopg.org/install/)), but a reproducible developer environment should match CI using Python 3.11. The Python 3.11 interpreter is not installed/registered on this machine, so that venv cannot be created yet. Do not install into the global interpreter.

After installing Python 3.11, create a venv with `py -3.11 -m venv backend\.venv` from the repository root, then install `backend\requirements.txt` with `backend\.venv\Scripts\python -m pip install -r backend\requirements.txt`.

## Pool sizing

Current defaults are `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_POOL_TIMEOUT=30`, and `DB_POOL_RECYCLE=1800`. Set these based on deployment replicas and Supabase limits; account for total possible connections as `(pool_size + max_overflow) × replicas`.