# GoVan local demo dataset

This demo runs on an isolated SQLite clone at `%LOCALAPPDATA%\GoVan\demo-database\govan-demo.sqlite`. The original `backend\govan.db` is used only as the clone source and is never seeded, reset, migrated, or re-created by the demo initializer. When the clone is behind the current Alembic head, initialization upgrades only the private demo clone before seeding it.

All newly generated accounts and records are synthetic. Passwords are random and stored only in the ACL-restricted private file `%LOCALAPPDATA%\GoVan\demo-database\credentials.json`. A short copy-friendly account sheet is generated beside it as `%LOCALAPPDATA%\GoVan\demo-database\DEMO_LOGIN.txt`. Do not copy passwords into source control, screenshots, or presentations. Existing source accounts are retained in the clone with their existing password hashes; their passwords are not changed or disclosed by this setup.

## Initialize and verify

From the repository root in PowerShell:

```powershell
$py = '.\backend\venv\Scripts\python.exe'
& $py .\backend\scripts\demo_dataset.py --initialize
& $py .\backend\scripts\demo_dataset.py --verify
```

`--initialize` creates the clone from the current local SQLite source if the demo clone does not exist, upgrades that private clone to the current Alembic head when needed, then seeds synthetic data idempotently. `--verify` is read-only and reports row counts, SQLite integrity, foreign-key violations, and Alembic revision. The source database is never migrated.

## Start and stop demo services

Double-click `START_GOVAN_DEMO.bat` or run:

```powershell
.\START_GOVAN_DEMO.bat
```

The launcher switches services only when the listeners match known GoVan processes. It refuses to stop an unrelated program occupying a required port. Services run in a detached local supervisor and use the demo clone. To stop the recognized GoVan services before resetting the clone:

```powershell
.\START_GOVAN_DEMO.bat -StopOnly
```

Then reset only the clone from the current original SQLite file and reseed:

```powershell
& $py .\backend\scripts\demo_dataset.py --reset
& $py .\backend\scripts\demo_dataset.py --verify
.\START_GOVAN_DEMO.bat
```

Never delete the demo database while services are running. `--reset` replaces only the private demo clone; it does not alter the original SQLite file.

## Local URLs

- Public GoVan website: <http://127.0.0.1:5500/>
- Organization enrollment: <http://127.0.0.1:5500/enroll.html>
- API health: <http://127.0.0.1:8000/health>
- API docs: <http://127.0.0.1:8000/docs>
- Organization Admin and Fleet Manager portal: <http://127.0.0.1:5173/>
- Parent and Driver PWA: <http://127.0.0.1:5174/>
- Super Admin portal: <http://127.0.0.1:5175/>

For Android over USB, enable USB debugging and accept the authorization prompt. The persistent supervisor restores reverse mappings for ports 8000, 5173, 5174, 5175, and 5500. It records service status under `%LOCALAPPDATA%\GoVan\logs` and maintains the development email outbox under the same private directory.

## Synthetic walkthrough

Use account emails from `credentials.json`; do not use the emails to infer a password. The file contains a per-account randomly generated password, role, and organization metadata. Account families include one demo Super Admin, one organization admin, two fleet managers, ten independent/enterprise drivers, guardians, and students.

- **Admin dashboards:** sign in to Super Admin at `http://127.0.0.1:5175/`, select either Lahore Student Mobility demo organization, then open **Demo Control Center** to see that organization's route map and simulated GPS controls. Sign in to Organization Admin at `http://127.0.0.1:5173/` as the North demo admin to see North's dashboard and map only.
- **Flutter app:** on the welcome screen, choose **Explore demo data**, then select Student, Parent / Guardian, or Driver. This opens the original local demo workspace backed by `mock_transport_repository.dart`; its sample changes stay in memory and do not call the API. Normal sign-in continues to use live API data.

- **Parent discovery:** sign in as `demo.guardian01@govan.test` in the Parent PWA, search **Johar Town** to **Lahore Learning Campus North (Demo)**, then choose an active verified provider and request transport for the linked child. The request is synthetic and can be accepted by the provider account that owns that listing.
- **Independent driver:** sign in as `demo.driver01@govan.test` to view the independent listing and draft listing workflows. The published listing is active; the draft is not publicly discoverable.
- **Enterprise:** use a demo enterprise driver and the matching organization manager to demonstrate active membership and invitation states. Enterprise actions remain subject to server-side membership permissions.
- **Organization enrollment:** the Super Admin portal includes synthetic pending verified, pending unverified, and rejected application examples. No real organization is represented and no email is sent.
- **Tracking:** seeded active trip locations are simulated and explicitly marked as synthetic. They are not live GPS or real vehicles.
- **Safety:** seeded SOS rows show supported open/resolved states only. Creating an SOS does not dispatch emergency services.

The dataset uses synthetic names, accounts, routes, fares, and local demo records. It does not represent real market validation. The controlled development outbox does not verify real SMTP delivery. Attendance is represented only through existing trip stop events where supported; this seed does not add a separate per-student attendance model or claim individual check-in verification.
