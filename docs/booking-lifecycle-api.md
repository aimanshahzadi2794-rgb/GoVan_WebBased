# Booking lifecycle API

All endpoints require a Bearer JWT. Dates use ISO `YYYY-MM-DD`. Lists accept `limit` (1–500) and `offset`.

| Method and path | Roles | Purpose |
|---|---|---|
| `POST /bookings/requests` | Guardian, Passenger | Submit a date-specific request. Guardian body: `{student_id, route_id, service_date, boarding_stop_id, dropoff_stop_id}`. Passenger body: `{route_id, service_date, boarding_stop_id, dropoff_stop_id}`; optional `student_id` must equal the authenticated passenger. Creates `pending`; Passenger identity comes from JWT. |
| `GET /bookings/requests` | Guardian | List requests created for students linked to the guardian. |
| `PATCH /bookings/requests/{id}/cancel` | Guardian | Cancel own pending request. |
| `GET /bookings/management` | Fleet Manager, Organization Admin, platform admin | List with optional `status`, `service_date`, `route_id`, `student_id`, `limit`, `offset`. Tenant roles are organization-scoped. |
| `POST /bookings/{id}/approve` | Fleet Manager, Organization Admin, platform admin | Body `{trip_id, service_date?}`. Requires a scheduled trip on the booking route with an assigned driver, active route vehicle, and available capacity. |
| `POST /bookings/{id}/reject` | Fleet Manager, Organization Admin, platform admin | Body `{rejection_reason}`. |
| `POST /bookings/{id}/cancel` | Fleet Manager, Organization Admin, platform admin | Cancel a pending or confirmed booking only while its trip is scheduled. |
| `GET /bookings/driver/assignments` | Driver | Assigned confirmed passengers with only student name and pickup/drop-off stops. |
| `POST /bookings/` | Passenger (deprecated legacy compatibility) | Accepts the old `{route_id, boarding_stop_id?, dropoff_stop_id?}` body and creates a pending request without a service date; it never confirms or reserves capacity. New clients must use `POST /bookings/requests`, which requires a service date. |
| `PATCH /bookings/{id}/cancel` | Passenger (legacy compatibility) | Cancels only own pending requests. |

States: `pending → confirmed`, `pending → rejected`, `pending → cancelled`, `confirmed → cancelled` (manager only, while the assigned trip remains scheduled), and `confirmed → completed` when the assigned trip ends. Rejected, cancelled, and completed bookings are terminal. Guardians can cancel only their own pending requests; Passengers can cancel only their own pending requests through the legacy cancellation path. Managers cannot cancel bookings on active or completed trips. Every decision is single-shot; invalid transitions return 409. Rejection requires a reason of at least five non-whitespace characters. Invalid date/stop input returns 422; hidden cross-tenant/unlinked resources return 404; duplicate active student/date requests return 409. Date-aware duplicate checking is serialized with SQLite `BEGIN IMMEDIATE` for both Guardian and Passenger requests.

Approval requires an existing scheduled trip on the requested route, matching organization driver/vehicle assignment, ordered pickup/drop-off stops on that route, and a valid requested service date. Capacity is per trip and service date, based on the route's assigned vehicle capacity. Only confirmed rows with that trip/date count; cancelled/rejected rows do not, and unallocated synthetic bookings do not. SQLite approvals acquire `BEGIN IMMEDIATE` before reading decision state or capacity, then commit the booking, notification and activity record together. A concrete trip has one `service_date`. A trip created without a date is bound to the request date on its first approval; subsequent approvals must use that same date. Conflicts return 409. `POST /trips/` accepts an optional `service_date` when a manager schedules a run.

The additive Alembic revision `e28fd54a9b17` adds `trips.service_date`. Existing trips are backfilled only when all dated bookings assigned to a trip agree on exactly one date. Ambiguous legacy trips remain `NULL` and require reconciliation; the application does not guess their service day. Those trips are excluded from date-specific passenger tracking and trip-audience notifications until reconciled. No booking rows are removed.

Notification side effects are database notifications only; push/SMS delivery is not provided. Event-key uniqueness prevents duplicate notifications. Trip-audience queries require confirmed, non-synthetic bookings whose `trip_id` and `service_date` both match the trip, then notify active linked Guardians in the same organization. Approaching-stop notifications use the same booking scope. Audit actions are stored in the existing activity log.

`GET /trips/active-for-me` returns active trips only when a confirmed non-synthetic booking matches both `trip_id` and `service_date`. Guardian children remain restricted to active passenger accounts linked to the authenticated Guardian in the same organization. `ActiveTripForPassengerOut` includes `service_date`.

Example request:

```json
{"student_id": 42, "route_id": 7, "service_date": "2027-01-15", "boarding_stop_id": 12, "dropoff_stop_id": 18}
```

The response is the existing `BookingOut` contract, including `status`, `service_date`, `trip_id`, `decision_at`, `approved_by_user_id`, and `rejection_reason`.
