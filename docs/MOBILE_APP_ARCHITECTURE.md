# GoVan Flutter Mobile App Architecture

> **Status:** Target architecture and workflow plan. Documentation only. This does not imply that the Flutter project is already integrated with the API.
> **Companion docs:** [AI workflows](./AI_FRONTEND_WORKFLOWS.md) · [Web dashboard](./WEB_DASHBOARD_ARCHITECTURE.md) · [Design system](./DESIGN_SYSTEM.md)

## 1. Target and starting point

The final product has **one Flutter application** for two authenticated roles:

- **Parent / Guardian** — a guardian may select and act for a child only when the shared backend verifies a `GuardianLink` to that passenger.
- **Driver** — views assigned work, operates a trip, shares location during an active trip, records stop/attendance events, and raises an SOS.

`GoVan-main/` is the supplied Flutter starting project (GetX routes/controllers, Customer and Owner local-demo paths). Its current route set is splash/welcome/login/signup/role plus `/customer` and `/owner`; the sample flows use local/mock data and are not current FastAPI integrations. Adapt this project rather than creating another Flutter app. Rework the legacy Customer workflows into Parent/Guardian workflows; remove Owner as a mobile role. The legacy Owner work moves to Fleet Manager web. Design and build Driver flows in Flutter.

`govan-app/` is a separate current React PWA and useful reference: it contains API-connected Passenger, Guardian and Driver screens, browser GPS watch, trip start/end, stop events, SOS, notifications, and an in-memory location retry queue. It is not the final mobile shell. Port the relevant workflows and explicitly improve native background and durable offline behavior; do not represent the web PWA implementation as a Flutter capability.

Both mobile roles call the **existing FastAPI backend and shared database**. Role, organization, route, passenger, booking and trip authorization are server-owned.

## 2. App structure and navigation

Use role-aware navigation after `/auth/me` resolves. Keep a shared login/session, notification inbox, profile, connectivity/sync status, and accessible map primitives; keep Parent and Driver task navigation separate.

| Area | Parent / Guardian | Driver |
|---|---|---|
| Primary navigation | Home · Find transport · My children/trips · Notifications · Profile | Run sheet · Active trip · Attendance · Notifications · Profile |
| Default landing | Next child trip and booking status; choose linked child when more than one | Assigned trips today and active-trip state |
| Emergency action | View linked-child incident notifications; linked-child SOS action is proposed and server-authorized | Prominent SOS action for own active trip (current API exists) |
| Role switching | Only after the backend session establishes authorized roles; do not infer a role from the legacy Flutter signup selector | Same |

Suggested Flutter feature modules: `auth`, `guardian`, `booking`, `tracking`, `driver_trip`, `attendance`, `notifications`, `offline_sync`, `profile`, and shared `api_client`/design components. This is a target organization, not a claim about existing folders.

## 3. Parent / Guardian workflow

### 3.1 Sign in and select a linked child

1. Authenticate using the existing auth API and load the current user. Do not locally create a GuardianLink.
2. For a `guardian` account, load **current** `GET /guardian/passengers`. Each returned passenger is a verified same-organization GuardianLink result.
3. If no children are returned, show a clear “No linked children” state and instructions to contact the organization/Fleet Manager. Do not offer an unverified child ID entry.
4. Cache the selected child ID only as a UI preference. Every child-specific API call must still be authorized server-side.
5. A passenger account may use passenger-scoped endpoints for itself. It is not automatically a Guardian account.

The current **`GET /trips/active-for-me?passenger_id={id}`** accepts `guardian` and `passenger`. For a guardian it checks that a requested passenger belongs to that guardian through `GuardianLink` and shares the organization; reject 403 responses and return to child selection. The server remains authoritative even if the client has stale cached links.

### 3.2 Discover a suitable route and request a booking

1. Guardian chooses a linked child, pickup point, school/destination and schedule. Use existing route/stop data as the browse baseline. Do not expose another child's exact pickup or booking.
2. Show route, boarding/drop-off stops, provider, service days/time and capacity only when the backend supplies those values.
3. Optional AI matching is **proposed**: `POST /ai/matching/recommend`. A recommendation explains proximity, school/destination, schedule, capacity and fare factors. It is not a seat reservation.
4. Guardian reviews selected stops and submits a booking request for the linked child. The server revalidates GuardianLink, organization, route, stop ownership/order, vehicle capacity, and schedule at submission.
5. Show explicit states: Requested / Awaiting approval, Confirmed / Seat reserved, Rejected / No seat reserved, Cancelled / Seat released. The current API does not implement this request/approval state machine (see Section 7).
6. Cancellation is available only for the booking owner or a guardian whose link is still valid. The API rechecks authority on every cancel. Show confirmation and whether the reservation was released.

### 3.3 Trip tracking and notification

- Load linked child active trips using current `GET /trips/active-for-me`; display trip status, vehicle location/time, route stops and stop events if present.
- Clearly label a missing or old location as stale. The current response can include `eta_minutes`; label it as a current baseline/schedule estimate and show its observation time. AI ETA confidence and prediction provenance are **proposed**, not current.
- Show trip started, vehicle approaching, delay, trip ended and safety/SOS notifications from the authenticated notification feed. A notification is not a substitute for an acknowledged backend action.
- Parent view of stop progress is not student attendance. Current `TripStopEvent` records vehicle arrival/departure at a route stop only. Student pickup/drop-off attendance needs the proposed attendance events.

### 3.4 Legacy Flutter Customer screen migration

| Existing Flutter screen | Adaptation |
|---|---|
| `CustomerDashboard` | Parent home: next trip, linked-child switcher, booking status, alerts. Remove demo points/zero counters. |
| `BookRideScreen`, `AvailableRoutesScreen`, `RouteDetailsScreen` | API-backed route search/match, stop selection, fare/capacity transparency, booking request. Replace hard-coded route list and success-only confirmation. |
| `MyTripsScreen`, `TrackVanScreen` | Child-authorized trip list and live map; remove invented dates, fares and “2 km / 5 min” placeholders. |
| `NotificationsScreen` | Authenticated notification inbox, read state, delivery/source status. |
| `SupportScreen`, `CustomerProfileScreen` | Parent profile and support details from current user/org APIs; mark unsupported payments/wallet features as unavailable until designed. |
| Owner list/details/payment screens | Parent-facing operator information only when current organization/route API has the data. No legacy Owner ID relationship or manual payment claim. |

## 4. Guardian permissions, booking, and seat reservations

### GuardianLink permission boundary

Current implemented support:

- `GET /guardian/passengers` returns passengers linked to the authenticated guardian and in the same organization.
- `GET /trips/active-for-me?passenger_id=...` checks the GuardianLink before returning a selected child's active trip.
- Organization managers can manage links through current `GET /users/{passenger_id}/guardians`, `POST /users/{passenger_id}/guardians`, and `DELETE /users/{passenger_id}/guardians/{guardian_id}`. Link creation validates roles and same organization.
- Current `GET /bookings/` is not guardian-scoped; current `POST /bookings/` and `PATCH /bookings/{booking_id}/cancel` require the `passenger` role. A guardian cannot currently create/cancel a child's booking through those routes.

**Proposed contract:** add guardian-scoped operations such as `POST /guardian/passengers/{passenger_id}/bookings`, `GET /guardian/passengers/{passenger_id}/bookings`, and `PATCH /guardian/passengers/{passenger_id}/bookings/{booking_id}/cancel`, or equivalent backend handlers. Each request must verify authenticated guardian → active GuardianLink → passenger role/organization → booking belongs to that passenger. A client-supplied passenger ID alone grants no authority. If the link is removed, future access and actions are denied; organization policy determines any existing-booking transfer/cancel workflow.

### Booking approval and capacity rules

These are **target business rules**, not a description of the current booking state machine:

1. Booking request includes passenger, route, boarding stop, drop-off stop and applicable service date/run. Server verifies both stops belong to the route and drop-off sequence follows boarding sequence.
2. Seat capacity is enforced by the backend using the assigned vehicle's actual capacity, under a transaction/locking strategy that prevents concurrent overbooking. A matching result or client-side count never reserves a seat.
3. A requested booking holds a provisional seat until an organization-configured approval expiry. Fleet Manager approval moves it to Confirmed and keeps the reservation; rejection or expiration releases it. Guardian cancellation releases it once and records the actor/reason/time.
4. Capacity is checked on each route segment: a booking consumes one seat from boarding through drop-off; overlapping passenger segments may not exceed vehicle capacity. If the product initially adopts whole-route capacity instead, document that simpler rule and validate it consistently.
5. Do not count cancelled, rejected, expired, or completed historical bookings as current reservations. Prevent duplicate active reservations for the same passenger and same run unless an explicit product rule permits them.
6. Current backend limitations: `Booking.status` is currently `confirmed/cancelled`; `POST /bookings/` immediately creates a confirmed booking for a passenger; capacity checks count confirmed bookings on the route against the attached vehicle's capacity. There is no guardian booking permission, pending approval/expiry, service-run reservation, segment-load calculation, or booking decision endpoint. All of those gaps must be addressed in FastAPI before the Flutter UI can claim to enforce the target rules.

## 5. Driver mobile workflows — designed target

The Flutter ZIP has **no Driver workflow**. The React PWA `DriverDashboard.jsx` is a reference: today it fetches own trips/routes/vehicles, starts/ends trips, sends GPS every ~7 seconds, reads stop events and keeps an in-memory location queue. The Flutter implementation must supply native mobile UX and durable behavior.

### 5.1 Driver day and run sheet

1. Driver signs in as `driver`; load only trips assigned to that driver (`GET /trips/` is role-filtered), associated route, vehicle, stops and status.
2. Today / upcoming / active / completed sections; show no-assignment, no-network and permission states separately.
3. Trip detail shows route polyline/stops, scheduled pickup/drop times, vehicle, passenger/stop manifest limited to operational need, accessibility/notes only if available, and contact/dispatch method supplied by the organization.
4. **Proposed** pre-trip vehicle/safety checklist and defect report. Current maintenance records exist for managers but there is no driver inspection/checklist endpoint.

### 5.2 Start, background GPS and trip end

1. Driver confirms the assigned run and taps Start. Current `POST /trips/{trip_id}/start` permits the assigned driver to start a scheduled trip.
2. Only after the backend acknowledges start does the app enter Active. Request foreground/background location permission with a clear purpose explanation. During an active trip only, capture timestamped coordinates, accuracy and device health. Stop location collection on confirmed trip end/logout or trip revocation.
3. Current `POST /trips/{trip_id}/location` accepts `lat`, `lng`, and optional accuracy during an active own trip; the server timestamps receipt. The React PWA sends approximately every 7 seconds; this is not proof that the Flutter app already runs in the background.
4. Target Flutter behavior: Android foreground location service with persistent system indicator where required; iOS background-location mode/permission and OS-limited delivery. Respect denied/revoked permission and battery-saving restrictions; surface “sharing paused” and do not claim live tracking without fresh server telemetry.
5. End trip via current `POST /trips/{trip_id}/end`; show server-confirmed state. If offline, display “End pending sync” until acknowledged.

### 5.3 Stops and student attendance

- Current `GET /trips/{trip_id}/stops` returns vehicle stop events; current `POST /trips/{trip_id}/stops/{stop_id}/reached` marks the assigned driver's stop arrival. Location update can also create/close stop events by proximity. These are not per-student attendance.
- **Proposed** attendance UI shows expected linked passengers at each boarding/drop-off stop. Driver records boarded / not boarded / dropped off / not dropped off with time and actor. A QR/roster confirmation can be considered, but avoid collecting unnecessary child identifiers or relying on unverified names.
- Proposed backend endpoints: `GET /trips/{trip_id}/manifest`, `POST /trips/{trip_id}/attendance-events` (batch/idempotent), `GET /trips/{trip_id}/attendance-events`, with each passenger tied to a confirmed booking and a valid stop/sequence. Parent receives an event only after backend acceptance.
- Offline attendance stays visibly pending and is replayed with a stable event ID; the backend deduplicates and rejects wrong-trip, wrong-passenger, wrong-stop, duplicate or out-of-order events. Driver can review queued events before/after sync; don't silently convert a failed write to “present.”

### 5.4 Driver safety, alerts and profile

- Current `POST /alerts/` allows a driver to raise an SOS, optionally scoped to the driver's own active trip. Current `GET /alerts/mine` lists the driver's own alerts. Current `GET /notifications/` and `PATCH /notifications/{notification_id}/read` provide notification feed/read status.
- Add a one-step SOS affordance with confirmation/cancel window and clear sending/sent/failed states. If offline, show that the SOS did **not** reach dispatch; present configured emergency call guidance if the organization has supplied it. Do not imply local delivery equals dispatch receipt.
- Proposed automated route deviation/stale GPS/unexpected-stop alerts are separate from SOS and are designed in [AI_FRONTEND_WORKFLOWS.md](./AI_FRONTEND_WORKFLOWS.md#5-eta-safety-and-matching--proposed-ai-layer-over-current-operations).
- Current `PATCH /drivers/me/profile` updates supported driver profile fields. Vehicle assignment is a manager action via current `PATCH /drivers/{driver_id}/assign`, not driver self-service.

## 6. Background operation, offline data and notifications

### Offline behavior

| Data/action | Target offline behavior |
|---|---|
| Run sheet, assigned route/stops, minimal trip manifest | Encrypted, time-bounded local cache for the signed-in driver; show last sync time and stale state. Clear sensitive cache on logout/account change. |
| GPS for a server-confirmed active trip | Durable local queue with captured time, coordinates, accuracy and stable event ID. Batch/retry in order; expose queued count and last successful upload. Current API lacks captured-at/idempotency/batch fields, so propose these before relying on durable replay. |
| Stop/attendance event | Durable pending event, stable ID, trip/stop/passenger and event time; server acknowledgement required for final status. Proposed idempotent API. |
| Booking request/cancel and guardian/child selection | No offline reservation or cancellation claim. Queue as a draft only; revalidate GuardianLink and capacity online before submission. |
| Trip start/end | Require server acknowledgement to finalize state. If offline during an already-active trip, keep telemetry queued and show start/end pending actions; define dispatch fallback. |
| Notifications | Show cached notifications with timestamps and a sync indicator; read state is pending until current read endpoint succeeds. Push is not currently configured by the API. |
| SOS | Surface send failure explicitly. A queued SOS is not delivered; provide organization-configured emergency contact guidance when available. |

Current PWA offline banner and its in-memory location queue are not equivalent to a durable Flutter background queue. Proposed API support includes `captured_at`, `event_id`/idempotency key, ordered batch upload and acknowledgement for telemetry and attendance.

### Notification delivery

- **Current:** authenticated `GET /notifications/` list and `PATCH /notifications/{notification_id}/read`; backend creates database notification records for existing events. The React UI polls; no current device-token registration or APNs/FCM delivery endpoint is mounted.
- **Proposed:** Flutter registers an installation token through an authenticated endpoint such as `POST /notifications/device-tokens`, supports refresh/revoke, and receives push with opaque notification ID/deep link only. App fetches authoritative details from the shared API. Respect OS opt-in and per-user preferences, de-duplicate push and in-app entries, and don't include child coordinates or sensitive details in lock-screen payloads.

## 7. Mobile API inventory (current and missing)

All paths below are current FastAPI routes unless labeled proposed. Full endpoint inventory is in the [web architecture](./WEB_DASHBOARD_ARCHITECTURE.md#6-backend-api-inventory-current-vs-proposed).

| Mobile function | Current endpoint(s) | Gaps / proposed endpoint(s) |
|---|---|---|
| Sign-in/session | `POST /auth/login`, `GET /auth/me`, `POST /auth/forgot-password`, `POST /auth/reset-password` | Refresh/revocation/device session behavior should be confirmed from deployment contract; don't invent client behavior. |
| Linked children | `GET /guardian/passengers` | Link changes remain organization-manager endpoints. No client-created link. |
| Parent active trip | `GET /trips/active-for-me?passenger_id=...` | Per-child booking history endpoint for guardian: proposed `GET /guardian/passengers/{id}/bookings`. |
| Route/stop browse | `GET /routes/` | Matching recommendation: proposed `POST /ai/matching/recommend`. |
| Passenger booking | `GET /bookings/`, `POST /bookings/`, `PATCH /bookings/{id}/cancel` | Current routes require passenger; guardian-scoped create/list/cancel, approval/rejection, expiry, and capacity reservation are proposed. |
| Driver assignment/trips | `GET /trips/`, `GET /routes/`, `GET /vehicles/` | Manager assignment current: `PATCH /drivers/{driver_id}/assign`; no driver shift/self-claim endpoint. |
| Start/GPS/stops/end | `POST /trips/{id}/start`, `POST /trips/{id}/location`, `GET /trips/{id}/stops`, `POST /trips/{id}/stops/{stop_id}/reached`, `POST /trips/{id}/end` | Background-friendly captured timestamp, idempotent batch telemetry and student attendance events are proposed. |
| Trip path (manager view) | `GET /trips/{id}/path` | Current authorization is organization-manager scoped; driver/guardian access to historical path is not provided by this route. |
| SOS and notifications | `GET /alerts/mine`, `POST /alerts/`, `GET /notifications/`, `PATCH /notifications/{id}/read` | Guardian SOS on behalf of linked child and push-token registration/delivery are proposed. |
| Reverse geocode | `GET /geocode/reverse?lat=...&lng=...` | Rate-limit/cache UX; no forward geocoding or place search endpoint is listed here. |

## 8. Delivery phases

1. **Foundation:** Flutter API/session integration; role resolution; parent GuardianLink child selector; driver own-run-sheet and trip start/stop/end using current endpoints.
2. **Core operations:** parent route/booking states with backend permission/capacity contracts; driver durable GPS, attendance contract, explicit offline sync; notification inbox.
3. **AI workflows:** matching, clustering, route optimization and human approval; show provenance and fallbacks. All `/ai/*` contracts remain proposed until implemented.
4. **Future:** push delivery, model management, analytics and richer low-connectivity operation once backend support/security review is approved.

Do not train models or infer real Lahore accuracy from simulated data. Keep AI recommendations assistive and human-approved.
