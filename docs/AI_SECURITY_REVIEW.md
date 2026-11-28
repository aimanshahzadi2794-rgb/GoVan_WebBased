# GoVan AI Security, Privacy & Reliability Review

> **Document type:** Security & Governance Assessment (documentation only — no code modifications)
> **Version:** 1.0
> **Date:** 2026-11-25
> **Companion Docs:** [AI_INTEGRATION_ARCHITECTURE.md](./AI_INTEGRATION_ARCHITECTURE.md) | [AI_API_DESIGN.md](./AI_API_DESIGN.md) | [AI_FRONTEND_WORKFLOWS.md](./AI_FRONTEND_WORKFLOWS.md)

---

## 1. Threat Model & Scope

Introducing AI clustering, route optimization, ETA prediction, parent-van matching, and automated GPS safety monitoring increases the sensitivity and blast radius of GoVan data:
- **Children's precise home pickup coordinates** (`StudentTransportProfile`, `Stop`) are high-risk PII/safety assets.
- **Real-time vehicle trajectories** (`TripLocation`) reveal where children are at specific times.
- **Automated route mutations** (`OptimizationResult` approval) directly impact physical transport operations and driver assignments.

This review evaluates controls across GoVan's existing `backend/app/deps.py`, `auth.py`, `models.py`, and the proposed `app/ai/` layer.

---

## 2. Multi-Tenant & Organization Isolation

### 2.1 Existing Controls & Found Gaps
- **What exists (`app/deps.py`)**: `ensure_organization_access` returns `404 Resource not found` (anti-enumeration) on cross-tenant mismatches; `scope_organization_query` filters tenant rows; suspended organizations are blocked at login and `get_current_user` (`403`).
- **Critical existing bug found during inspection**: Self-registered users (`/auth/register`) have `organization_id = None`. In `bookings.py`, `trips.py`, and `guardian.py`, queries filter with `Column == user.organization_id`, which compiles to `= NULL` (always false in SQL), while `create_booking` compares in Python (`None == None` is true).
- **AI Isolation Requirements**:
  1. Every AI job (`ClusterRun`, `OptimizationResult`, `SafetyAlert`, `AIConfig`, `StudentTransportProfile`) **must** carry an explicit, non-nullable (or strictly checked) `organization_id` and filter through `scope_organization_query` / `ensure_organization_access`.
  2. **Cross-tenant data leakage in ML models**: Never pass `organization_id` or raw school/student IDs as encoded features into a shared global ETA model, or expose per-org historical travel patterns to another tenant's matching response.
  3. **Demo vs. Production Isolation**: Keep `/demo/*` (`"GoVan Lahore Demo Fleet"`) isolated; AI training pipelines must exclude `Organization.name == "GoVan Lahore Demo Fleet"` and `data_origin == "synthetic"` when training production ETA models.

---

## 3. RBAC & Strict Resource Scoping Matrix

| Resource / Action | `super_admin` / `admin` | `organization_admin` | `fleet_manager` | `driver` | `passenger` | `guardian` |
|---|---|---|---|---|---|---|
| Run clustering / optimization | Any org | Own org | Own org | ❌ 403 | ❌ 403 | ❌ 403 |
| Approve / reject optimization | Any org | Own org | Own org | ❌ 403 | ❌ 403 | ❌ 403 |
| Manage AI config thresholds | Any org | Own org | Read only (`GET`) | ❌ 403 | ❌ 403 | ❌ 403 |
| View/resolve safety alerts | Any org | Own org | Own org | ❌ 403 | ❌ 403 | ❌ 403 |
| Train / activate ETA ML models | ✅ Allowed | ❌ 403 | ❌ 403 | ❌ 403 | ❌ 403 | ❌ 403 |
| View platform-wide AI analytics | ✅ Allowed | ❌ 403 | ❌ 403 | ❌ 403 | ❌ 403 | ❌ 403 |
| Parent-van matching (`/matching/recommend`) | Any org | Own org | Own org | ❌ 403 | Own org | Own org |
| Predict ETA (`/eta/predict`) | Any org | Own org | Own org | Own active trip only | Confirmed booking route only | Linked child's confirmed booking route only |

### 3.1 Parent & Guardian Access Only to Linked Children
- **Rule**: A `guardian` may **only** query ETA, active trip locations, notifications, or matching profiles for `passenger_id` values present in `GuardianLink` where BOTH `guardian_link.guardian_id == user.id` AND `passenger.organization_id == user.organization_id` (matching `trips.py:active_trips_for_passenger`).
- **Missing check to enforce**: In `POST /ai/matching/recommend`, if a guardian passes a `passenger_id` (to match for a specific child), reject with `404` or `403` unless verified in `GuardianLink`.
- **Recommendation**: Split `organization_admin` vs. `fleet_manager` permissions cleanly (currently `ORGANIZATION_MANAGER_ROLES` treats them identically in `deps.py`): only `organization_admin` (and `super_admin`) should mutate `ai_config` or approve operator-level billing/fare changes, while `fleet_manager` manages clustering, optimization, and safety alerts.

### 3.2 Driver Access Only to Assigned Trips
- **Rule**: Consistent with `trips.py:_get_own_trip`, drivers may only submit GPS updates (`POST /trips/{trip_id}/location`) or query ETA (`GET /ai/eta/predict`) for trips where `trip.driver_id == user.id` and `trip.status == "active"`.
- **Forbidden**: Drivers must **never** access `/ai/clustering/*`, `/ai/optimization/*`, `/ai/safety/alerts` (which may expose other drivers' incidents), or unbooked student home coordinates (`StudentTransportProfile`). Drivers only receive approved `Route` stop coordinates.

---

## 4. Protection of Children's Precise Location Data

| Risk | Mitigation Control |
|---|---|
| **Home address exposure via stops** | Never name `Stop` records after a student's name or house number (use locality/landmark names, e.g., `"WAPDA Town Block D Corner"`, or aggregate pickup points within 100–200 m during clustering). |
| **Broad exposure of `StudentTransportProfile`** | Only `fleet_manager` / `organization_admin` (for clustering/optimization) and the owning `passenger` / linked `guardian` may read `pickup_lat`, `pickup_lng`. Never return individual student pickup coordinates in public matching responses (`POST /ai/matching/recommend` returns route `Stop` coords, never other students' homes). |
| **Active trip vehicle tracking leak** | `GET /trips/active-for-me` and `GET /ai/eta/predict` must return vehicle coordinates **only** while `trip.status == "active"` and **only** to passengers/guardians with a `confirmed` booking on that route. Once `trip.status == "completed"`, stop serving `last_lat`/`last_lng` to parents/passengers. |
| **Reverse-geocoding leakage** | `GET /geocode/reverse` proxies coordinates to external Nominatim. Never send child home coordinates automatically in background loops; only reverse-geocode route-level stops or alert locations on explicit UI demand. |
| **Colab / offline ML exports** | Before exporting trip/GPS data for external training (e.g., Google Colab), strip `passenger_id`, `guardian_id`, `driver_id`, `name`, `email`, `phone`, and snap coordinates or use derived distances (`remaining_distance_km`, `road_segment_id`). |

---

## 5. GPS Data Retention & Lifecycle Policy

Currently `TripLocation` and `TripStopEvent` grow unboundedly with no archival or TTL purge.

| Data Class | Retention Window | Action at Expiry |
|---|---|---|
| Raw `TripLocation` breadcrumbs | **90 days** (operational audit & safety review) | Aggregate to route-segment travel-time statistics (anonymized features for ETA training), then hard-delete raw `(lat, lng, recorded_at)` rows. |
| `TripStopEvent` (arrival/departure) | **180 days** | Retain anonymized segment/dwell aggregates; purge raw trip-linked timestamps after 180 days unless flagged under an open incident. |
| `SafetyAlert` & `EmergencyAlert` | **365 days** (or longer per school compliance) | Redact unnecessary exact GPS coordinates after resolution + retention window; retain audit summary. |
| `OptimizationResult` | **180 days** for `rejected` / `failed`; **indefinite** (or org lifetime) for `approved` | Approved proposals remain linked to `Route.optimization_result_id` for auditability. |
| Offline Driver GPS Queue (`govan-app`) | Trip duration only | Flush on reconnect; discard queued breadcrumbs older than active trip end time. |

---

## 6. API Rate Limiting & Abuse Prevention

As noted in `DEVELOPMENT_STATUS.md` and `TESTING_REPORT.md`, **no rate limiting currently exists** in `backend/app/main.py`.

### Recommended Rate Limits (via `slowapi` or Redis-backed middleware before public deployment)

| Endpoint Group | Suggested Limit | Rationale |
|---|---|---|
| `POST /auth/login`, `/auth/forgot-password`, `/auth/reset-password` | `5 req / min / IP` + account lockout backoff | Prevent credential stuffing & reset abuse |
| `POST /ai/clustering/run`, `POST /ai/optimization/run` | `5 req / 5 min / org` (and max 1 concurrent running optimization per org) | OR-Tools CVRPTW is CPU-bound; prevents solver DoS |
| `POST /ai/matching/recommend` | `30 req / min / user` | Prevents scraping all route schedules/fares across an area |
| `GET /ai/eta/predict` | `30 req / min / user` | Aligns with 6s UI polling (10 req/min normal) with headroom |
| `POST /trips/{trip_id}/location` | `20 req / min / driver` (1 ping / 3s max) | Driver PWA sends every 7s; prevents GPS flood/DB lock |
| `GET /geocode/reverse` | `1 req / sec` global upstream throttle + cache | Required by OpenStreetMap Nominatim Usage Policy |

---

## 7. Model & Solver Input Validation

Every AI entry point must validate domain bounds beyond basic Pydantic types to prevent garbage-in/garbage-out failures, solver hangs, or NaN crashes:

1. **Geographic Bounds (Lahore / Regional Guardrail)**:
   - Global schema check: `lat in [-90, 90]`, `lng in [-180, 180]`, reject `NaN` / `Inf` (`allow_infinity=False`, `math.isfinite`).
   - Operational sanity check (configurable per org): warn or reject coordinates > 150 km from organization center before building OSRM matrices (prevents massive fallback anomalies).
2. **GPS Quality Filtering (`POST /trips/{trip_id}/location` & Safety Monitor)**:
   - Require `accuracy >= 0` when provided; ignore route-deviation triggers when `accuracy > 100 m` to prevent cell-tower jitter alerts.
   - Reject impossible teleportation jumps (implied speed > 140 km/h between consecutive pings) before feeding features into ML ETA or safety averages.
3. **Solver Resource Caps (`optimization.py`)**:
   - Hard cap `max_stops_per_run <= 250`, `max_vehicles <= 50`, and `solver_time_limit_sec <= 60`.
   - Run OR-Tools inside a bounded threadpool (`anyio.to_thread.run_sync`) so C++ solver execution never blocks the FastAPI `asyncio` event loop.
4. **ETA Inference Bounds (`eta.py`)**:
   - Clamp `remaining_distance_km` to `[0.0, 200.0]`, `current_dwell_at_stop` to `[0, 3600]`, and predicted ETA output to `[1, 240]` minutes; fall back to OSRM baseline if output is non-finite or negative.

---

## 8. Audit Logs for AI-Generated Decisions & Route Changes

GoVan already has `ActivityLog` (`models.py`) and `GET /audit-logs/` (`routers/audit.py`). Extend `deps.log_activity()` to record every AI lifecycle action with actor, organization, timestamp, and structured JSON `details`:

| `ActivityLog.action` | `entity_type` | Recorded `details` Payload |
|---|---|---|
| `ai.clustering.executed` | `organization` | `{"algorithm": ..., "students_count": ..., "clusters_count": ..., "outliers_count": ...}` |
| `ai.optimization.started` | `optimization_result` | `{"route_ids": [...], "vehicle_ids": [...], "deadline": "08:00"}` |
| `ai.optimization.approved` | `optimization_result` | `{"routes_updated": [...], "distance_saved_km": ..., "time_saved_min": ..., "approval_note": ...}` |
| `ai.optimization.rejected` | `optimization_result` | `{"reason": ...}` |
| `ai.safety.alert_resolved` | `safety_alert` | `{"alert_type": ..., "trip_id": ..., "resolution_note": ...}` |
| `ai.config.updated` | `ai_config` | `{"feature": ..., "changed_keys": [...]}` |
| `ai.model.trained` | `model_metadata` | `{"model_type": ..., "version": ..., "data_source": ..., "mae": ..., "baseline_mae": ...}` |
| `ai.model.activated` | `model_metadata` | `{"version": ..., "previous_version": ..., "data_source": ...}` |

---

## 9. Synthetic vs. Real Data Governance Checklist

- [ ] `govan_dataset/synthetic/` and `govan_dataset/real_pilot/` remain strictly separated (never ingest synthetic CSVs into production DB tables).
- [ ] Any `ModelMetadata` row with `data_source == "synthetic"` is tagged in API responses and UI, and **blocked** from auto-activation in production.
- [ ] Never report synthetic evaluation MAE/RMSE as real-world Lahore transport accuracy.
- [ ] Fix pre-existing security/schema prerequisites alongside Phase 1: enable `PRAGMA foreign_keys=ON` for SQLite, migrate from `ensure_sqlite_schema()` to Alembic, fix `organization_id = None` SQL equality bug, and add rate limiting before public pilot launch.
