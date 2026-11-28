# Dataset-backed API guide

All endpoints below require the existing bearer JWT. They return normalized data only; `dataset_source_rows.payload`, password hashes, credential material, and source-map internals are never returned.

Dataset query indexes are added by reviewed revision `d7c2a91b4e60` after `b85a1479640d`: organization/student lookups, booking passenger/route status filters, and ordered trip GPS time windows. The migration adds indexes only; it changes no rows.

## Schools and student profiles

| Method and path | Access |
|---|---|
| `GET /schools?limit=50&offset=0&search=` | Any authenticated user; catalog data is paginated (limit 1–100). |
| `GET /schools/{school_id}` | Any authenticated user; returns 404 for unknown IDs. |
| `GET /students/transport-profiles?limit=50&offset=0&student_id=` | Platform admins: all. Organization admins/fleet managers: assigned organization only. Guardians: linked active passenger profiles only. Passengers: their own profile only. Other roles: 403. |
| `GET /students/transport-profiles/{student_id}` | Same profile authorization rules; out-of-scope records return 404. |

`GET /vehicles?limit=100&offset=0` and `GET /drivers?limit=100&offset=0` preserve their array response shape and are paginated. These responses now identify synthetic vehicles/users; vehicle source status/seats and driver dataset license/availability labels are separate fields. `GET /organizations?limit=100&offset=0` remains organization-manager-only and tenant-scoped; organization output includes synthetic/verification status, service areas, and subscription plan.

Student responses include school, pickup/dropoff details, assigned operator/vehicle/route, and synthetic provenance. They omit email, source IDs, raw CSV rows, and password data.

## Routes and stops

`GET /routes` and `GET /routes/{route_id}` retain the existing route response fields. The list supports `limit` (default 50, maximum 100) and `offset`. Responses add stored source distance/duration, route status/class/source, `is_synthetic`, and stop estimates. The original WKT remains stored in `route_dataset_details.geometry_wkt`; APIs return `route_geometry_wgs84` as `{longitude, latitude}` points in EPSG:4326. The existing `geometry` field remains its legacy `[latitude, longitude]` representation. Dataset estimates are source values; the API does not add a live-traffic claim or synthetic live ETA.

Stops include sequence, coordinates, estimated arrival/departure strings, and simulated boarding/dropoff counts. These are identified as simulated when attached to a synthetic route.

## Trips and GPS path

`GET /trips?limit=100&offset=0` is paginated (maximum 500) and tenant-scoped. `GET /trips/{trip_id}/path` preserves its list response and accepts `limit` (default 500, maximum 1,000), `offset`, `start_at`, and `end_at`. The bounds are inclusive; invalid reversed ranges return 422. There is no unbounded GPS response.

`GET /trips/{trip_id}` returns the authorized trip summary and its dataset label fields. The guardian/passenger trip list includes trips on their assigned student route; trips accessed through booking-only legacy links remain limited to active trips.

Drivers can read their own trip path. Organization managers are restricted to their organization. Guardians can read paths for linked active students' assigned routes or trips explicitly allocated to those students; passengers receive the equivalent self-only scope. Platform admins can read all. Out-of-scope trips return 404. Each GPS point contains coordinates, timestamp, speed, heading, road-segment ID, remaining distance, simulation flag, and trip-level operational versus scheduled/simulated timestamps as separate fields.

The existing trip response includes `is_simulated`, scheduled time, simulated actual start/arrival, and simulation source. Operational `started_at`/`ended_at` remain separate and null for imported simulated runs.

## Bookings

`GET /bookings?limit=100&offset=0` is paginated (maximum 500) and retains the existing list shape. Passengers see their bookings, guardians see bookings for linked active students, managers see their organization, and platform admins see all. The response adds nullable requester, service date, trip and stop assignments, requested pickup/dropoff/time, synthetic flag, source status, and decision timestamp. `allocation_state` is `unallocated`, `partially_allocated`, `scheduled`, or `legacy_route`; only a booking with both trip and service date is scheduled. Legacy real bookings retain the route-only classification for compatibility.

Reads have no notification side effects. The synthetic bookings have no trip/date/stop assignments and are pending in the application lifecycle, while their original status and timestamps remain preserved as source fields. Unallocated synthetic bookings are excluded from confirmed route capacity summaries and booking capacity checks.

## Authorization matrix

| Resource | Platform admin | Organization manager | Guardian | Passenger | Driver | Unauthenticated |
|---|---|---|---|---|---|---|
| School catalog | Read | Read | Read | Read | Read | 401 |
| Student transport profile | All | Assigned organization | Linked active students | Own profile | 403 | 401 |
| Route | All | Own organization | Own organization | Own organization | Own organization | 401 |
| Trip/path | All | Own organization | Linked students' assigned routes/allocated trips | Own assigned route/allocated trips | Own trips | 401 |
| Booking | All | Own organization | Linked active students | Own bookings | 403 | 401 |
| Organizations | All | Own organization | 403 | 403 | 403 | 401 |

Object reads outside a tenant or guardian relationship return 404 to avoid ID enumeration. Route and school catalog reads expose no source payload or account credentials.

## Example responses

`GET /schools/{id}`:

```json
{"id": 7, "name": "School Demo", "area": "Central", "latitude": 31.5, "longitude": 74.3, "is_synthetic": true}
```

`GET /students/transport-profiles/{student_id}` (other profile fields abbreviated here):

```json
{"student_id": 31, "student_name": "Synthetic Student S0001", "school": {"id": 7, "name": "School Demo", "area": "Central", "latitude": 31.5, "longitude": 74.3, "is_synthetic": true}, "pickup_area": "Central", "destination_area": "North", "assigned_operator_id": 2, "assigned_vehicle_id": 9, "assigned_route_id": 14, "is_synthetic": true}
```

`GET /routes/{id}` includes this structured geometry and enriched stop shape:

```json
{"is_synthetic": true, "distance_km": 10.016, "estimated_duration_min": 27, "route_geometry_crs": "EPSG:4326", "route_geometry_source": "synthetic_route_on_osm", "route_geometry_wgs84": [{"longitude": 74.2686, "latitude": 31.5397}], "stops": [{"id": 51, "name": "Central", "lat": 31.5397, "lng": 74.2686, "sequence": 1, "estimated_arrival_time": "06:15", "estimated_departure_time": "06:17", "is_simulated": true}]}
```

`GET /trips/{id}` and one item from `GET /trips/{id}/path`:

```json
{"id": 85, "status": "scheduled", "is_simulated": true, "started_at": null, "ended_at": null, "scheduled_start_at": "2026-01-05T06:15:00", "simulated_actual_start_at": "2026-01-05T06:16:00", "simulated_actual_arrival_at": "2026-01-05T06:45:00", "label_delay_minutes": 0}
```

```json
{"id": 901, "trip_id": 85, "lat": 31.54, "lng": 74.27, "recorded_at": "2026-01-05T06:16:00", "speed_kmh": 13.2, "heading": 42.7, "road_segment_id": "segment-1", "distance_remaining_km": 10.0, "is_simulated": true, "operational_started_at": null, "scheduled_start_at": "2026-01-05T06:15:00", "simulated_actual_start_at": "2026-01-05T06:16:00"}
```

`GET /bookings` retains the existing fields and adds allocation/provenance:

```json
{"id": 210, "passenger_id": 31, "route_id": 14, "status": "pending", "created_at": "2026-01-24T09:24:00", "requested_by_user_id": 18, "trip_id": null, "service_date": null, "schedule_time": "06:15", "requested_pickup": "Central", "requested_dropoff": "North", "source_status": "confirmed", "is_synthetic": true, "decision_at": null, "allocation_state": "unallocated"}
```
