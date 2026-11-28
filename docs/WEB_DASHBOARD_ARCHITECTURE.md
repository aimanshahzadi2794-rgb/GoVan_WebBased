# GoVan React Web Dashboard Architecture

> **Status:** Target architecture. Current API routes below were inspected in `backend/app/main.py` and `backend/app/routers/`. Items marked proposed do not currently exist.
> **Companion docs:** [AI workflows](./AI_FRONTEND_WORKFLOWS.md) · [Mobile app](./MOBILE_APP_ARCHITECTURE.md) · [Design system](./DESIGN_SYSTEM.md)

## 1. Product boundary

The final web product is **one React web dashboard** based on `admin-web/`, for **Fleet Manager** and **Super Admin**. The existing `govan-app/` React PWA is not a second final app; its Parent/Guardian and Driver workflows migrate to the one Flutter app. Both final apps call the same FastAPI backend and shared database.

The current `admin-web` is React + Vite with a custom CSS system and tabs for Overview, Vehicles, Drivers, Routes, Trips, Demo Control Center, History, Reports, Users, Organizations, Alerts, and Audit. It already scopes many operational queries by organization and shows Organizations only to a platform admin. Preserve this foundation and Premium SaaS design direction; modularize features into pages/components rather than growing the existing large `AdminDashboard.jsx` monolith.

## 2. Role and information boundaries

| Target role | Scope | Navigation and permitted work |
|---|---|---|
| **Fleet Manager** | One assigned organization. Backend organization filter is mandatory on every query and mutation. | Operational overview, vehicles, drivers, routes/stops, trips, bookings, maintenance, organization reports, safety/SOS triage, AI Route Planner and approval. |
| **Super Admin** | Platform-wide administration and aggregates; child-level operational data remains minimized. | Platform analytics, organization administration, audit, platform configuration and proposed AI/model governance. Organization-specific work should be entered with an explicit scoped context and visible organization label. |

Current backend roles include `super_admin`, legacy `admin`, `organization_admin`, and `fleet_manager`. The current React UI treats `admin` and `super_admin` as platform admin in places, while organization managers are scoped. The final product role policy should map `admin` to Super Admin only if authorized by backend RBAC; map `organization_admin` to Fleet Manager permissions only if explicitly approved. Do not create an Owner role or infer privileges from the legacy Flutter Owner model. `owner` is not a current backend role.

## 3. Fleet Manager dashboard

### Operational navigation

1. **Operational Overview** — organization-scoped fleet, active trips, route and driver summary, open alerts, vehicle status and report period. Put urgent actions first; link each metric to its filtered work queue.
2. **Vehicles** — capacity/status, assigned driver, route usage, maintenance history and service records. Seat availability must come from backend reservation rules; the UI must not estimate confirmed seats from a stale list.
3. **Drivers** — list/profile, vehicle assignment and assigned trip load. A manager assigns drivers; drivers do not self-assign vehicles through the current API.
4. **Routes & Stops** — current route geometry, sequence, service days/times, attached vehicle and stop management; show current route versus AI proposal explicitly.
5. **Trips & History** — scheduled/active/completed status, trip path/stop events, last location freshness and delay. Use current `/trips/` and scoped detail endpoints; avoid assuming a polling rate is an SLA.
6. **Bookings & Capacity** — request state, linked passenger/guardian context as allowed, route/stops, vehicle capacity, approval/cancellation history. The current API has no approval queue or guardian relationship view in bookings; those are API gaps, not front-end-only switches.
7. **Maintenance** — vehicle maintenance records and completion state.
8. **Safety / Alerts** — current SOS list, acknowledgement/resolve; future AI alert queue in a visually separate filter/category.
9. **AI Route Planner** — clustering → optimization → comparison → explicit approval, as described in [AI_FRONTEND_WORKFLOWS.md](./AI_FRONTEND_WORKFLOWS.md#4-fleet-manager-ai-route-planner--proposed).
10. **Operational Reports** — same-organization trip, booking, vehicle and alert metrics. Label date filters and definitions.

### Map and route planner states

- Default map layers show published routes/stops, active vehicle location and operational events from current APIs.
- Proposed optimization preview uses distinct candidate styling (dashed/alternate color) and can be toggled against current route geometry. Legend describes route source and timestamp.
- Cluster view shows pickup clusters/outliers without exposing unnecessary student PII. A cluster or solver output remains a recommendation until a manager approves it.
- Approval/rejection captures authenticated actor, time, optional note, selected route actions and the exact proposal version. A stale proposal must be revalidated by the backend before apply.
- Demo Control Center stays labeled **Demo** and is not presented as a production AI feature or live operational recommendation.

## 4. Super Admin Platform Analytics — separate surface

This is a separate navigation group and API permission from Fleet Manager operational analytics. It must not simply render a Fleet Manager dashboard with an organization filter removed.

**Proposed platform indicators:** active organizations, fleet/routes/trips aggregates, organization-level adoption of route recommendations, aggregate safety rates, service coverage, and ETA model health with dataset provenance and evaluation period. Show organization-level aggregates and suppress personally identifying child-level details. Synthetic, demo and real-pilot data must be visibly separated.

**Current:** the web app has an Organizations area, Audit, and generic `/reports/summary`; organization managers receive their organization scope and platform-admin roles may query broader scopes subject to backend rules. There is no current dedicated AI platform analytics endpoint, model registry, model metrics endpoint, or AI model activation control.

**Proposed platform-only APIs:** `GET /ai/analytics/platform`, `GET /ai/eta/models`, `GET /ai/eta/models/{model_id}/metrics`, and tightly controlled `POST /ai/eta/train`/activation workflow. Training/activation must be inaccessible to Fleet Managers and must block synthetic-only models from production activation by policy.

## 5. Flutter Owner functionality moved to Fleet Manager web

The supplied Flutter Owner implementation is local demo data (Owner ID, business/payment fields, owner-specific routes/bookings/vans/customers/trips/earnings/profile). The backend has no `Owner` entity or Owner role. Map useful operational intent to existing organization-scoped models; do not port its legacy identity or payment assumptions literally.

| Flutter ZIP Owner screen/function | React Fleet Manager target | Current API support |
|---|---|---|
| Owner Dashboard | Operational Overview | `/vehicles/summary`, `/reports/summary`, and domain list endpoints; summary coverage depends on the current response. |
| Owner Routes / Add Route | Routes & Stops | `GET/POST/PATCH/DELETE /routes/`; route owns ordered stops. |
| Owner Bookings / confirm payment | Bookings & Capacity queue | `GET /bookings/`, but there is no approval/payment-confirm endpoint; proposed booking decision API and payment workflow only if separately approved. |
| Owner Vans | Vehicles | `GET/POST/PATCH /vehicles/`, vehicle status route. |
| Owner Customers | Users/Guardian relationships | `GET /users/` and admin-managed GuardianLink routes, with PII minimization. |
| Owner Trips | Trips & History | `GET/POST /trips/`, start/location/path/stops/end; assignment/authorization constraints apply. |
| Owner Earnings | No direct equivalent | Not implemented. Do not imply fares, payments, earnings or payment confirmation exist. |
| Owner Profile | Organization settings | `GET/POST/PATCH/DELETE /organizations/` where role permits; no legacy Owner profile or JazzCash/bank fields should be copied without a product/API decision. |

## 6. Backend API inventory: current vs proposed

The existing FastAPI app is a modular monolith mounted from `backend/app/main.py`. These are **implemented routes**, not proposed contracts. Trailing slash is shown as mounted in code.

| Domain | Implemented methods and paths |
|---|---|
| Health | `GET /health` |
| Auth | `GET /auth/bootstrap-status`; `POST /auth/register`, `/auth/login`, `/auth/forgot-password`, `/auth/reset-password`; `GET /auth/me` |
| Vehicles | `GET /vehicles/`, `/vehicles/summary`; `POST /vehicles/`; `PATCH /vehicles/{vehicle_id}/status`, `/vehicles/{vehicle_id}` |
| Drivers | `GET /drivers/`; `PATCH /drivers/me/profile`, `/drivers/{driver_id}/assign` |
| Routes | `GET /routes/`; `POST /routes/`; `PATCH /routes/{route_id}`; `DELETE /routes/{route_id}` |
| Trips | `GET /trips/`, `/trips/active-for-me`, `/trips/{trip_id}/path`, `/trips/{trip_id}/stops`; `POST /trips/`, `/trips/{trip_id}/start`, `/trips/{trip_id}/location`, `/trips/{trip_id}/stops/{stop_id}/reached`, `/trips/{trip_id}/end` |
| Bookings | `GET /bookings/`; `POST /bookings/`; `PATCH /bookings/{booking_id}/cancel` |
| SOS alerts | `GET /alerts/`, `/alerts/mine`; `POST /alerts/`; `PATCH /alerts/{alert_id}/resolve` |
| Notifications | `GET /notifications/`; `PATCH /notifications/{notification_id}/read` |
| Maintenance | `GET /maintenance/`; `POST /maintenance/`; `PATCH /maintenance/{record_id}/complete` |
| Geocode | `GET /geocode/reverse` |
| Demo | `GET /demo/status`, `/demo/map`, `/demo/eta`; `POST /demo/initialize`, `/demo/reset`, `/demo/cluster`, `/demo/compare`, `/demo/schedule`, `/demo/traffic/{scenario}`, `/demo/simulation/control/{action}`, `/demo/simulation/tick` |
| Users / guardian relationships | `GET /users/`; `POST /users/`; `PATCH /users/{user_id}`; `GET /users/{passenger_id}/guardians`; `POST /users/{passenger_id}/guardians`; `DELETE /users/{passenger_id}/guardians/{guardian_id}` |
| Organizations | `GET /organizations/`; `POST /organizations/`; `PATCH /organizations/{organization_id}`; `DELETE /organizations/{organization_id}` |
| Guardian linked children | `GET /guardian/passengers` |
| Reports | `GET /reports/summary` |
| Audit | `GET /audit-logs/` |

### Important current API semantics and gaps

- `GET /guardian/passengers` returns children from GuardianLink for the current guardian and same organization. `GET /trips/active-for-me` verifies the requested passenger against GuardianLink. `POST /bookings/` is **passenger-only**, creates a confirmed booking, and checks confirmed booking count against vehicle capacity at route level. `PATCH /bookings/{id}/cancel` is passenger-owned. No guardian booking proxy, approval queue, reservation expiry, or segment-capacity contract exists.
- `POST /trips/{id}/location` is the Driver GPS update; it accepts current location/accuracy and timestamps it server-side. It is not an offline batch/idempotent/background delivery contract. `TripStopEvent` represents vehicle stop arrival/departure, not student attendance.
- SOS `POST /alerts/` is distinct from AI route safety alerts. Current notifications are database-backed and fetched from `/notifications/`; there is no device-token/FCM/APNs API in the mounted routers.
- `/demo/cluster`, `/demo/compare`, `/demo/schedule`, `/demo/eta`, and `/demo/traffic/{scenario}` are implemented demonstration logic. They do not implement the proposed AI service, production optimization approval, learned ETA, or AI alert workflow.
- There is no `/ai` router in `backend/app/main.py`.

### Proposed/missing endpoint contracts

These are planning names only, not available routes. Backend/API implementation and security review are prerequisites.

| Capability | Proposed path(s) | Consumer |
|---|---|---|
| Guardian-child booking access | `POST/GET /guardian/passengers/{passenger_id}/bookings`; `PATCH /guardian/passengers/{passenger_id}/bookings/{booking_id}/cancel` | Flutter Parent/Guardian; each call verifies GuardianLink and organization. |
| Booking approval and reservation | `POST /bookings/{booking_id}/approve`, `POST /bookings/{booking_id}/reject` or equivalent state transition; include run/date, capacity transaction, expiry and audit fields. | React Fleet Manager; current booking state machine does not support approval. |
| Matching | `POST /ai/matching/recommend` | Flutter Parent/Guardian. Recommendation is not a reservation. |
| Clustering | `POST /ai/clustering/run` | React Fleet Manager Route Planner. |
| Optimization proposal/status/decision | `POST /ai/optimization/run`, `GET /ai/optimization/{opt_id}`, `POST /ai/optimization/{opt_id}/approve`, `POST /ai/optimization/{opt_id}/reject` | React Fleet Manager; approval revalidates and audits. |
| ETA | `POST /ai/eta/predict`; `GET /ai/eta/models`, `/ai/eta/models/{model_id}/metrics`; restricted `POST /ai/eta/train` | Flutter tracking and Super Admin model governance. |
| AI safety | `GET /ai/safety/alerts`; `PATCH /ai/safety/alerts/{alert_id}/acknowledge`, `/resolve`; `GET/PATCH /ai/safety/config` | React Fleet Manager queue/config. |
| Student attendance | `GET /trips/{trip_id}/manifest`; idempotent `POST /trips/{trip_id}/attendance-events`; `GET /trips/{trip_id}/attendance-events` | Flutter Driver and authorized Parent trip detail. |
| Offline GPS replay | Idempotent batch endpoint such as `POST /trips/{trip_id}/locations:batch` with event ID/captured timestamp and accepted/rejected acknowledgements. | Flutter Driver. |
| Push registration | `POST/DELETE /notifications/device-tokens` (or equivalent) | Flutter on-device notification delivery. |
| Platform analytics | `GET /ai/analytics/platform` | Super Admin only; aggregates, no child-level cross-tenant data. |

## 7. Capacity, approval, and analytics rules

- Server is authoritative for capacity. A future booking request reserves a seat only after a transactionally safe capacity check; client-side matching availability is advisory.
- Approval and cancellation have explicit state transitions and actor/time audit. Cancellation releases the reservation once. Route segment occupancy must account for overlapping boarding-to-dropoff intervals; counting total bookings per route alone can overstate/understate actual onboard load.
- Current backend has no trip service date/run field in booking reservation, pending approval status, or passenger-segment capacity calculation. The UI must not pretend that a complete reservation lifecycle already exists.
- Fleet Manager analytics stay organization operational. Super Admin Platform Analytics are separate, aggregate, cross-organization, permission-checked, and labeled by data provenance/time range.

## 8. Design, accessibility, and operational quality

Follow [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md): calm premium SaaS work surfaces, GoVan blue/teal identity, dense but readable tables, strong map/alert hierarchy, and shared status semantics with Flutter. Include keyboard access, focus states, screen-reader labels, responsive layout, clear empty/loading/error/stale states, and non-color status cues. The design system describes a target; current CSS is only its starting point.

Do not add AI badges without an operational action. Show source, freshness, confidence/limitations, constraints and a human decision on every AI proposal. Keep all synthetic/demo values visibly labeled and never claim real Lahore traffic or transport demand from simulations.
