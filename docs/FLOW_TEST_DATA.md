# Local flow-test data

This fixture is separate from the existing demo database. It is intended for
local manual testing, with fictional accounts and a fixed local test password.
Do not use it in production.

## Create and run

From the repository root in PowerShell

```powershell
cd backend
python scripts/flow_test_dataset.py
$env:DATABASE_URL = "sqlite:///C:/Users/Hanan/Desktop/GoVan_WebBased/backend/.local/flow-test.sqlite"
$env:GOVAN_ENV = "development"
$env:GOVAN_AUTO_CREATE_SCHEMA = "0"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

The initializer creates two fictional organizations and refuses to replace an
existing flow-test database. To add any missing organizations to an existing
flow-test database without replacing its bookings or other activity, run
`python scripts/flow_test_dataset.py --extend` from `backend`. Existing
organizations are left unchanged. If your
checkout is in a different folder, adjust the absolute database path above.
The SQLite file is ignored by Git.

## Accounts and search

North and South
each have an admin, driver, student and linked guardian. Use
`{role}.{organization}@flow.test`, for example `admin.north@flow.test`, where role is
`admin`, `driver`, `student` or `guardian`. The local test password is
`FlowTest123!`.

Search for pickup **Johar Town Test Stop** and drop-off
**Lahore Test Learning Campus**. Both organizations should appear in a fresh
fixture. Each organization has a vehicle, route with stops and scheduled trip.
Their routes run Monday through Friday.

## Try the flow

1. Sign up with a new email and select an organization from the search results.
2. Sign in as that organization's admin and approve the membership request.
3. Sign in as the new member. A new guardian needs a student link from the
   organization admin before requesting a ride. Alternatively, use the seeded
   guardian account, which already has a linked student.
4. Submit a booking for a future weekday using the route's ordered stops.
5. The management booking API exposes pending requests at
   `GET /bookings/management?status=pending` and decisions at
   `POST /bookings/{booking_id}/approve` or `/reject`. Approval needs the
   scheduled trip ID for the same route and a service date. The current admin
   dashboard does not include a booking-decision screen.

## Point the clients at the test API

For Flutter on a connected phone, replace the IP with your PC's current Wi-Fi
address and run from `GoVan-main`

```powershell
flutter run -d R58W41QPJTM --dart-define=API_BASE_URL=http://192.168.11.178:8001
```

For the organization admin website, start Vite from `admin-web`

```powershell
$env:VITE_API_URL = "http://localhost:8001"
npm run dev
```

For the web app, set the same environment variable in `govan-app` before
running `npm run dev`. Restart the relevant frontend if it was already running.
