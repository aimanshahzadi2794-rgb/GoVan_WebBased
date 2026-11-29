# Complete Feature Matrix

Statuses are based on observed code paths and tests, not on UI presence alone. **Complete and verified** means the relevant automated check or prior observed execution passed; it does not mean production acceptance.

| Feature | UI/client path | API/backend/data path | Classification | Evidence / gap |
|---|---|---|---|---|
| Account registration | Admin first-admin form; PWA login/register; Flutter auth screen | `POST /auth/register` → `User` row, bcrypt hash | **Implemented but unverified** (admin/PWA); **Complete and verified** for Flutter auth adapter tests | Payloads align with `UserCreate`; no live deployment test. Public roles exclude organization managers. |
| Login/token | Admin and PWA login; Flutter `AuthService` | `POST /auth/login` form → JWT, `/auth/me` | **Complete and verified** for backend targeted tests and Flutter auth tests | Admin/PWA localStorage and cached user; Flutter secure token storage and restore. No real device test. |
| Role authorization / tenant scope | Admin role gate; PWA role dashboard; Flutter role routing | JWT user lookup, role dependencies, organization query scope | **Implemented but unverified** | Backend tests include tenant access; frontend cached role does not replace server checks. |
| Password reset | PWA login UI; backend endpoints | `/auth/forgot-password`, `/auth/reset-password`, hashed token table | **Partially implemented** | Token lifecycle exists; no mail/SMS delivery integration, so ordinary user cannot receive token. |
| Organization enrollment | Static website CTA → admin `/?tab=organizations`; admin form | `/organizations/` create requires platform admin | **Partially implemented** | CTA is not public self-enrollment. No application/approval workflow or manager provisioning. |
| Organization management | Admin Organizations tab | list/create/update/delete; organization DB rows | **Implemented but unverified** | Prior auth/org tests passed; delete detaches user, vehicle, route org IDs. |
| Fleet/vehicle management | Admin dashboard | `/vehicles/`, status/update/summary; `vehicles` | **Implemented but unverified** | Vehicle model/API and admin forms; no live fleet operation test. |
| Maintenance records | Admin vehicle detail UI | `/maintenance/` routes; `maintenance_records` | **Implemented but unverified** | CRUD/complete API exists. Admin UI calls `/vehicles/{id}/maintenance`, while discovered backend router is mounted under `/maintenance`; confirm route prefix before treating UI action as functional. |
| Driver management/assignment | Admin Drivers tab; PWA driver profile | `/drivers/`, `/drivers/{id}/assign`, `/drivers/me/profile`; users/vehicles | **Implemented but unverified** | API and admin calls align for assignment/profile; live lifecycle not tested. |
| Route and stop management | Admin route editor; PWA browse routes | `/routes/` CRUD, nested stops; route/stop tables | **Implemented but unverified** | Routing uses configurable OSRM or straight-line estimate. |
| Trip scheduling/lifecycle | Admin trip creation/history; PWA driver trip actions | `/trips/` create/start/location/stops/end; trip tables | **Implemented but unverified** | Backend lifecycle and tracking tests exist; current full test result pending in test report. |
| Passenger booking | PWA passenger dashboard | legacy `/bookings/` POST and cancel; booking table | **Implemented but unverified** | Backend retains deprecated root POST, and newer `/bookings/requests` flow exists. PWA uses legacy endpoint. |
| Booking approval | Admin booking management | `/bookings/management`, approve/reject/cancel | **Implemented but unverified** | Backend state transitions and tests present; current complete UI/API execution not performed. |
| Guardian-child links | PWA guardian view; Admin Users editor | `/guardian/passengers`, `/users/{id}/guardians`; `guardian_links` | **Implemented but unverified** | Access and association APIs exist. |
| Live trip tracking | PWA browser geolocation + passenger view; Flutter UI | `/trips/{id}/location`, path, active-for-me; trip-location table | **Implemented but unverified** in PWA/backend; **Mock/demo only** in Flutter | Browser location reporting code exists; no device/background tracking validation. Flutter screens do not use API repository. |
| Stop/attendance events | PWA driver UI; Flutter driver role UI | `/trips/{id}/stops/.../reached`, trip stop event rows | **Implemented but unverified** in PWA/backend; **Mock/demo only** in Flutter | Flutter records events only in process memory. |
| Notifications | PWA bell; Flutter updates screen | `/notifications/`, mark-read; persisted notification rows | **Partially implemented** | In-app DB notifications exist, clients fetch them; no FCM/APNs/web-push delivery or background delivery. |
| SOS/emergency alerts | PWA emergency panel; Flutter safety screen; admin resolution | `/alerts/`, `/alerts/mine`, resolve; `emergency_alerts` | **Implemented but unverified** in PWA/backend; **Mock/demo only** in Flutter | Backend persists/resolves alerts. Flutter’s `raiseSos` only appends to memory. No external escalation. |
| Reports | Admin reports tab | `/reports/summary` aggregate queries | **Implemented but unverified** | API/UI integration present; no audit-run user-level report acceptance. |
| Audit log | Admin History/Audit tabs | `/audit-logs/`; `activity_logs` | **Implemented but unverified** | Read/list and event logging paths present. |
| Demo simulation | Admin Demo Control Center | `/demo/*`, simulation and synthetic data | **Mock/demo only** | Explicitly demo operations; not evidence of live traffic or production data. |
| ETA/route optimization | Admin map/ETA; backend routing helper | OSRM optional; Haversine estimate fallback; demo scheduling/clustering | **Partially implemented** | No ML/AI prediction model or live traffic source established. |
| Public marketing site | Static HTML, CTA/config | Links to admin portal; no website business API | **Implemented but unverified** | Enrollment CTA leads to admin-only organization tab; production origin remains deployment-config dependent. |
| Flutter transport roles | Role home screens | `MockTransportRepository` only | **Mock/demo only** | Hard-coded children/routes/bookings/trips/notifications/alerts; no API or persistence. |

## Cross-cutting result

Backend persistence and API coverage are materially ahead of Flutter transport integration. The React PWA is the only inspected non-admin client whose transport screens call the backend. The public site is a static entry surface and does not itself create organization records.
