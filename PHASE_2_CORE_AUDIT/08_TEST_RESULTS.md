# Test Results and Verification

## Checks completed in prior tasks and reused

| Check | Actual result | Scope / limitation |
|---|---|---|
| `python -m pytest -q tests/test_auth.py tests/test_organizations.py` (backend) | **13 passed** | Focused auth and organization tests. Fixtures use an isolated temporary SQLite DB. |
| Flutter `flutter analyze --no-pub` | **No issues found** | Prior completed check; not physical-device validation. |
| Flutter `flutter test test/auth_and_entry_test.dart --no-pub` | **5 passed** | Client auth and UI tests with test doubles; not backend or transport E2E. |
| Prior DB TestClient probes | `/auth/bootstrap-status` 200; nonexistent login 401 | Verified repaired DB schema path at that time. |
| Prior Alembic metadata check | `alembic check` found no pending operations; current revision `e28fd54a9b17` | Reused only; no migration run in this audit. |

## Checks attempted during this audit

| Check | Result | Notes |
|---|---|---|
| Full backend `python -m pytest -q` | **97 passed**, exit code 0, 356.37 seconds | Uses `backend/tests/conftest.py`, which creates a temp DB under the system temp directory and drops/recreates only that test DB per test. No actual DB is targeted. Pytest reported 453 warnings, mostly JWT `datetime.utcnow()` deprecation. |
| `admin-web`: `npm run build`; `npm run lint` | **Could not run** | Node v20.19.6 returned `EPERM` resolving `C:\Users\Hp`; sandbox path restriction prevented the Node entry point from starting. |
| `govan-app`: `npm run build`; `npm run lint` | **Could not run** | Same Node `EPERM` issue. |
| Fresh Flutter analyze + targeted test | **Not verified in this run** | Command produced no output during polling and was interrupted; prior completed Flutter results above are the available evidence. |
| Browser/manual E2E; physical Android; production URL/CORS | **Not run** | No claim of these test types. |

## Safety

No source code was modified. No database migration, reset, or application-data write was run. The backend test fixture’s destructive DDL is confined to its generated temporary database; the full suite was only started after inspecting that fixture.

## Test warning

The full backend suite passed but emitted 453 warnings. PyJWT currently calls `datetime.utcnow()`, which is deprecated on the installed Python 3.14 runtime. This is not a test failure, but should be addressed in routine compatibility work.
