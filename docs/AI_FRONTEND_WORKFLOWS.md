# GoVan AI Frontend Workflows

> **Status:** Architecture plan. Documentation only; AI endpoints and screens marked **proposed** are not implemented unless explicitly listed as current below.
> **Companion docs:** [Mobile app architecture](./MOBILE_APP_ARCHITECTURE.md) · [Web dashboard architecture](./WEB_DASHBOARD_ARCHITECTURE.md) · [Design system](./DESIGN_SYSTEM.md) · [AI integration architecture](./AI_INTEGRATION_ARCHITECTURE.md) · [AI API design](./AI_API_DESIGN.md) · [AI security review](./AI_SECURITY_REVIEW.md)

## 1. Final product architecture

GoVan has two frontend applications and one shared platform:

```mermaid
flowchart LR
  PG[Parent / Guardian] --> M[Flutter mobile app]
  DR[Driver] --> M
  FM[Fleet Manager] --> W[React web dashboard]
  SA[Super Admin] --> W
  M --> API[Existing FastAPI backend]
  W --> API
  API --> DB[(Existing shared database)]
```

There is one Flutter mobile app for **Parent/Guardian and Driver**, one React web dashboard for **Fleet Manager and Super Admin**, the existing FastAPI backend, and the existing shared database. Do not create a second backend, app-specific API service, or database. Role authorization and tenant scope are enforced by the backend, not by hidden frontend navigation alone.

## 2. Inventory: current implementation versus target

| Codebase | What exists now | Target treatment |
|---|---|---|
| `admin-web/` | React + Vite desktop dashboard. Current tabs include Overview, Vehicles, Drivers, Routes, Trips, Demo Control Center, History, Reports, Users, Organizations, Alerts, and Audit. Organization scoping is present; Organizations is platform-admin-only. | Keep as the foundation for the single React web dashboard. Evolve Fleet Manager operational tools and separate Super Admin platform analytics. |
| `govan-app/` | A second React/Vite PWA for `driver`, `passenger`, and `guardian`. It has `DriverDashboard`, `PassengerDashboard`, `GuardianDashboard`, `PassengerLiveRoute`, notifications, SOS, and an offline banner. Driver GPS currently uses browser geolocation and an in-memory offline queue. | Do not treat this as the final mobile application. Preserve it as a workflow and API integration reference while migrating/adapting its mobile workflows into Flutter. |
| `GoVan-main/` | Supplied Flutter/GetX project. Its `Customer` and `Owner` paths use local `GetStorage`/controller demo data and placeholder screens; they are not an existing FastAPI-connected implementation. Its route set has splash/welcome/login/signup/role, `/customer`, and `/owner`; it has no Driver app flow. | Use as the Flutter starting point. Adapt Customer to Parent/Guardian, replace Owner mobile access with Driver, and move Owner capabilities to the Fleet Manager web role. Keep the Flutter platform; do not carry over mock business entities as backend facts. |

### React screens to migrate or adapt into Flutter

| Existing `govan-app` screen/component | Flutter target |
|---|---|
| `PassengerDashboard.jsx` | Parent route discovery, match results, child context, booking requests, and booking status. |
| `GuardianDashboard.jsx` | Parent home and linked-child selector; child list must come from the authenticated GuardianLink API. |
| `PassengerLiveRoute.jsx` | Parent trip map, vehicle freshness, route/stop progress, and ETA presentation. |
| `DriverDashboard.jsx` | Driver run sheet, start/end trip, route stops, GPS, and offline queue. This is a reference flow to be redesigned for native mobile/background operation. |
| `NotificationsBell.jsx` | Flutter notification inbox and trip/event details. Existing API is polling/read status; push delivery is proposed. |
| `EmergencyPanel.jsx` | Flutter Driver SOS; Parent SOS for a linked child requires a proposed Guardian-authorized API. |
| `OfflineBanner.jsx` | App-wide connectivity/sync state and queued-action count. |
| `MapView.jsx`, `LocationLabel.jsx`, `StatusPill.jsx`, `TopBar.jsx` | Rebuild as native Flutter map, accessible location/status components, and mobile app bars. These React components are not shared code. |

### Flutter ZIP screen mapping

| `GoVan-main` workflow | Final target |
|---|---|
| Customer dashboard, Book a Ride, Available Routes, Route Details | Parent/Guardian route discovery and booking. Replace hard-coded route/fare data and success-only booking action with API-backed results and booking state. |
| My Trips, Track Van | Parent trip list and live child tracking. Replace placeholder trip and location values with authorized backend data. |
| Notifications | Parent notification inbox; add push delivery only when token registration and delivery exist. |
| Support, Customer Profile | Parent support entry/profile. Profile fields must map to `User` data; payment/wallet fields are not current backend capabilities. |
| Owner list/details, owner payment details | Parent-facing transport/provider and payment information only when the API exposes approved organization data. Do not make the legacy Owner model a backend identity. |
| Owner dashboard, Owner Routes, Add Route, Owner Bookings, Owner Vans, Owner Customers, Owner Trips, Owner Earnings, Owner Profile | Fleet Manager web pages/tabs using organization-scoped API data. “Confirm payment” and earnings are not current backend capabilities; do not imply they are implemented. |
| Flutter route `/owner` | Remove from the target mobile role model; Owner capabilities move to Fleet Manager web. |
| Missing Driver flow in Flutter ZIP | Design and build the complete Driver mobile flow described in [MOBILE_APP_ARCHITECTURE.md](./MOBILE_APP_ARCHITECTURE.md). |

## 3. Implementation status vocabulary

- **Current:** route or user flow exists in repository code today. It may still be a prototype or use limited data; this label does not imply production readiness.
- **Proposed:** target design only. API paths under `/ai/` in the AI documents are proposed; `backend/app/main.py` mounts no AI router.
- **Future:** optional enhancement after the target workflows and backend contracts are approved.
- `/demo/*` is an implemented demo router. Its simple clustering, route comparison/scheduling, demo ETA, and traffic scenarios are not production AI services, are not the proposed `/ai/*` API, and must be labelled demo outputs in UI.

The current endpoint inventory and gaps are in [WEB_DASHBOARD_ARCHITECTURE.md](./WEB_DASHBOARD_ARCHITECTURE.md#6-backend-api-inventory-current-vs-proposed). The server already exposes GuardianLink-scoped child listing and active-trip reads, but `POST /bookings/` currently accepts the passenger role only. Guardian booking on behalf of a child therefore needs a proposed backend contract; the app must not work around that permission boundary.

## 4. Fleet Manager AI Route Planner — proposed

AI recommendations are a workflow from inspect → compare → human decision → activate. No AI action may silently rewrite an active route, booking, driver assignment, or trip.

### Step 1: Student clustering

1. Fleet Manager selects an organization/school scope, pickup cohort, and planning window.
2. UI submits eligible student pickup coordinates and parameters to **proposed** `POST /ai/clustering/run`.
3. Map shows cluster colors, school/destination markers, DBSCAN noise/outliers, route context, and aggregate counts. Student names and precise child locations are hidden unless needed for the task and authorized.
4. Retain algorithm options **Two-Stage DBSCAN + K-Means**, standalone **K-Means**, and **DBSCAN**. Show algorithm, parameters, data freshness, cluster count, outlier count, and constraints. Do not describe silhouette or a cluster as proof of an operationally feasible van route.
5. Manager reviews outliers and can change parameters or exclude a record with a reason. Accepted cluster IDs are inputs to route planning, not automatically saved student assignments.

```mermaid
flowchart LR
  A[Choose school, cohort, planning window] --> B[Proposed clustering request]
  B --> C[Map clusters, school markers, outliers]
  C --> D{Manager reviews}
  D -->|Adjust| A
  D -->|Continue| E[Proposed route optimization]
```

### Step 2: Optimization and comparison

1. Fleet Manager chooses eligible vehicles/drivers and constraints: seating capacity, pickup windows, service duration, route duration, school arrival deadline, shift/depot, accessibility, and allowed stops.
2. Submit to **proposed** `POST /ai/optimization/run`; return an operation ID (`202 Accepted`) if solved asynchronously. Poll **proposed** `GET /ai/optimization/{opt_id}` or use a future push/event channel.
3. Retain the OR-Tools CVRP/VRPTW direction: paired pickup/drop-off precedence, vehicle capacities, pickup time windows, school arrival deadlines, stop service times, and directed road travel costs. Compare current versus candidate distance/time, vehicles used, seat utilization, capacity by route segment, unserved students, window/deadline violations, and model/routing source. Any trade-off among distance, duration, fleet size and unserved demand should be visible/configurable, not hidden behind an “AI” label.
4. Map the existing OSM-backed route lines and proposed paths separately. A shortest-distance path is not a fastest, safest, or approved route.
5. Present candidate pickup/drop-off sequence, vehicle and driver, passenger load, constraint warnings, and the reason for each assignment. No result is activated merely because the solver returned a solution.

### Step 3: Human approval and activation

- **Proposed** `POST /ai/optimization/{opt_id}/approve` records the approving user, timestamp, selected routes/vehicle assignments, and optional note; it rechecks organization permissions, capacity, conflicts, and proposal freshness transactionally before activation.
- **Proposed** `POST /ai/optimization/{opt_id}/reject` records the decision and reason; existing route/booking assignments remain untouched.
- Allow route-level include/exclude and controlled edits before approval. Require an explicit confirmation if booked children or active trips are affected.
- Keep an immutable proposal/decision audit trail. Show “AI proposed” versus “Manager approved” provenance. Only a successful backend approval response changes operational state.

No current endpoint persists a route-planning proposal or approves/rejects an AI optimization. Existing `POST /demo/compare` and `/demo/schedule` are demo-only analysis.

## 5. ETA, safety, and matching — proposed AI layer over current operations

### ETA

- Proposed `POST /ai/eta/predict` accepts an active trip/current observation context and returns `eta_minutes`, optional confidence range, prediction source/version, observation time, and stale-input flag.
- Existing current baseline: `GET /trips/active-for-me` includes trip/vehicle/location data and a simple `eta_minutes` when available; it is not an `/ai` model API and has no production model-confidence contract.
- Retain baseline comparison: route/schedule estimate and current OSRM/haversine routing baseline where available, followed only later by a validated model. Preserve prediction source/model version, missing-model fallback and a visible stale-input state. Do not show a confidence interval unless the backend returns a calibrated one.
- UI must distinguish schedule estimate, current routing baseline, demo scenario, and a future real-pilot ML prediction. Never display a stale or missing observation as live precision. Do not show simulated/model claims as real Lahore accuracy.
- Proposed model training/evaluation and metadata endpoints: `POST /ai/eta/train`, `GET /ai/eta/models`, and `GET /ai/eta/models/{model_id}/metrics`. Restrict training/activation to authorized platform operators and label synthetic versus real-pilot provenance.

### Safety alerts

- Current emergency SOS is `POST /alerts/`; list/resolve current alert endpoints are in the API inventory. Current `POST /trips/{trip_id}/location` records GPS, triggers existing delayed/approaching notifications, and opens/closes vehicle stop events; it does not implement the full AI safety alert taxonomy.
- Proposed detector checks: route deviation against the route corridor, unexpected stop away from a stop, stale GPS, geofence breach, and delayed pickup. Include accuracy thresholds, cooldown/deduplication, evidence time/location, severity, and false-positive review state.
- Proposed Fleet Manager APIs: `GET /ai/safety/alerts`, `PATCH /ai/safety/alerts/{alert_id}/acknowledge`, `PATCH /ai/safety/alerts/{alert_id}/resolve`, and organization-scoped `GET/PATCH /ai/safety/config`.
- The previous design's initial thresholds are **proposed configuration defaults for review, not implemented or pilot-validated values**: route deviation above 500 m, excluding points within 200 m of a stop and low-accuracy fixes above 100 m; unexpected stop for at least 5 minutes within a 30 m cluster and farther than 200 m from stops; stale GPS after 3 minutes; 5 km geofence buffer; 5-minute alert cooldown. Surface configured thresholds and evidence with each alert; calibrate against a consented pilot before operational use.
- Alerts show evidence and action: map location, deviation distance/threshold, last good GPS, trip/vehicle/driver, created time, and status. Managers acknowledge/resolve with a note; do not auto-blame a driver or expose child data beyond role need.

### Parent-to-van matching

- Proposed `POST /ai/matching/recommend` ranks routes/stops using verified pickup, linked child’s school/destination, schedule, walking distance, accessible capacity, fare if provided, and service-area compatibility. Return factor scores and a plain-language explanation, not only a single opaque score.
- Retain the six-factor explanation surface: proximity, destination/school match, schedule, availability, fare, and operator/service-area coverage. Display walking distance, fare and seats only from current backend data; omit unavailable factors rather than fabricate them.
- Do not leak student/guardian identities in candidate search. A recommendation is not a booking and does not reserve a seat.
- Selecting a match opens a booking request with exact route, child, boarding and drop-off stops. The backend independently validates GuardianLink, organization, route-stop ownership, schedule, availability, and capacity before reserving.
- The current backend has no `/ai/matching/recommend` endpoint. `POST /bookings/` does not allow guardians today; see the permission contract in [MOBILE_APP_ARCHITECTURE.md](./MOBILE_APP_ARCHITECTURE.md#4-guardian-permissions-booking-and-seat-reservations).

## 6. Analytics must remain role-separated

### Fleet Manager — organization operational analytics

Use operational records scoped to the manager’s organization: active trips, fleet availability, route performance, driver assignments, bookings and capacity, maintenance, and open alerts. The current `/vehicles/summary` and `/reports/summary` are organization-scoped for managers. AI route adoption or ETA measures are proposed operational indicators and must show their data source and time window.

### Super Admin — platform analytics

Cross-organization aggregates are a separate, Super Admin-only surface, not an expanded Fleet Manager dashboard. Proposed `GET /ai/analytics/platform` may report tenant-level aggregates, adoption, service coverage, safety rates, and ETA model health. Retain the operator comparison concepts: vehicle count, seat utilization, on-time rate, safety alerts per 100 trips, and approved optimizations. Coverage summaries should report high aggregate request volume with weak/no supply only when such request data exists. ETA model health may compare MAE/RMSE to a declared baseline only on a labeled evaluation set. Proposed `GET /ai/eta/models` is a platform model governance surface. Do not expose child-level location, booking, or identity rows in cross-tenant widgets. The current web Organizations/Audit areas are existing capabilities; there is no dedicated AI platform analytics or model registry endpoint.

## 7. Parent and Driver journeys stay mobile-first

Parent discovery, GuardianLink authorization, booking state, live tracking, notifications, and the Driver GPS/stop/attendance workflow belong in Flutter. The current React PWA flows remain implementation references during migration, not the final mobile product. Detailed screens, offline behavior, background GPS, attendance and booking rules are in [MOBILE_APP_ARCHITECTURE.md](./MOBILE_APP_ARCHITECTURE.md).

## 8. Shared interaction and safety rules

1. The API is the source of truth for identity, organization scope, child links, capacity, route assignment, booking state, and approval state.
2. All children and trip data are minimized by role. A guardian can act only for a linked passenger returned by the authenticated GuardianLink scope.
3. Explain data freshness and source wherever AI or live location appears. If unavailable, say so; never fabricate confidence or precision.
4. Human approval is required before AI route/vehicle changes affect operations.
5. Network loss is visible and actions remain pending until acknowledged. The Driver app can queue selected telemetry; it cannot silently report queued GPS, attendance, SOS, or booking actions as delivered.
6. Current screens and APIs may be prototypes. Follow the current/proposed labels in companion docs and do not present demo endpoints as deployed AI.
