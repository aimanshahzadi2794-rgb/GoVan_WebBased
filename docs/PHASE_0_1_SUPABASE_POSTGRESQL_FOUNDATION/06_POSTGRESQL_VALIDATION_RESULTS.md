# PostgreSQL validation results

## Installation recovery (2026-12-04)

- Python launcher: `py -0p` reports no registered interpreters. Active interpreter: `C:\Users\Hp\AppData\Local\Programs\Python\Python314\python.exe`, Python 3.14.4, AMD64, `win-amd64`, first wheel tag `cp314-cp314-win_amd64`. Python 3.11 is unavailable locally.
- No repository venv exists. A disposable temp venv exists at `%TEMP%\govan-supabase-preflight-20261204`; it uses `--system-site-packages`, and psycopg remains absent.
- `backend/requirements.txt` already declares `psycopg[binary]>=3.2,<4`. Global SQLAlchemy is 2.0.35; global psycopg is absent; pip cache has no psycopg wheel. SQLAlchemy 2.0.35 parses `postgresql+psycopg` URLs and loads that dialect; DBAPI import/authenticated connection remain blocked without psycopg.
- CPython 3.14 is supported by Psycopg 3.3.9. The compatible Windows wheel is `psycopg_binary-3.3.9-cp314-cp314-win_amd64.whl` (3 MB); core wheel: `psycopg-3.3.9-py3-none-any.whl`. Official PyPI files: [binary release 3.3.9](https://pypi.org/project/psycopg-binary/3.3.9/#files), [core release 3.3.9](https://pypi.org/project/psycopg/3.3.9/#files). Python support details: [Psycopg installation guidance](https://www.psycopg.org/install/).
- Default pip networking failed with Windows socket permission errors. An escalated request reached official PyPI metadata, but the binary wheel download stalled/timed out in two bounded attempts. No global package, source, or requirement was changed.

## Manual offline install

Download the two exact wheels above into `$env:USERPROFILE\Downloads\psycopg-wheels`, then run:

```powershell
$Python = 'C:\Users\Hp\AppData\Local\Programs\Python\Python314\python.exe'
$Venv = Join-Path $env:TEMP 'govan-supabase-preflight-manual'
$WheelDir = Join-Path $env:USERPROFILE 'Downloads\psycopg-wheels'
& $Python -m venv --system-site-packages $Venv
& (Join-Path $Venv 'Scripts\python.exe') -m pip install --no-index --find-links $WheelDir 'psycopg[binary]==3.3.9'
& (Join-Path $Venv 'Scripts\python.exe') -c "import psycopg, sqlalchemy; print('psycopg', psycopg.__version__); print('SQLAlchemy', sqlalchemy.__version__)"
```

The venv isolates the PostgreSQL driver and reuses installed SQLAlchemy 2.0.35; global packages and project requirements remain unchanged. Use Python 3.11 instead if installed later to match CI.

## Connectivity and security

DNS, TCP/SSLRequest negotiation, and TLS certificate-chain/hostname verification previously passed; TLS 1.3 and `TLS_AES_256_GCM_SHA384` were observed. No PostgreSQL login/query succeeded because psycopg is unavailable. Server/database/user identity, schemas/tables, Alembic revision, roles/memberships, grants, RLS, Data API configuration, Supabase-managed schemas, and connection limits remain unverified. No SQL, DDL, migration, cloud object change, or data transfer occurred.

Repository Alembic has one head, `f3a7c9d2e610` (parent `a82f9c614d30`); cloud revision is unknown. PostgreSQL enum/default/index/FK behavior, case-insensitive email uniqueness, booking/capacity concurrency, and transaction/locking behavior remain unvalidated. Do not migrate `govan-dev`.

Safe Phase 0.1D target: a newly provisioned disposable PostgreSQL instance/database with no user data and a verified backup. Do not use `govan-dev` or the original SQLite database for destructive testing.