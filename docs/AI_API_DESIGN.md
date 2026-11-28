# GoVan AI API & Backend Integration Design

> **Document type:** Backend & API Specification (documentation only — no code modifications)
> **Version:** 1.0
> **Date:** 2026-11-25
> **Companion Docs:** [AI_INTEGRATION_ARCHITECTURE.md](./AI_INTEGRATION_ARCHITECTURE.md) | [AI_FRONTEND_WORKFLOWS.md](./AI_FRONTEND_WORKFLOWS.md) | [AI_SECURITY_REVIEW.md](./AI_SECURITY_REVIEW.md)

---

## 1. Overview & Design Principles

The AI intelligence layer integrates directly into the existing FastAPI modular monolith (`backend/app/main.py`) without introducing separate microservices or message brokers for the MVP.

- **Single new router**: `backend/app/routers/ai.py` mounted at prefix `/ai` (alongside the 16 existing domain routers).
- **Modular AI package**: `backend/app/ai/` housing pure-Python/ML services decoupled from HTTP transport.
- **Backward compatibility**: All existing endpoints (`/routes/`, `/trips/`, `/bookings/`, `/alerts/`, `/reports/summary`, `/demo/*`) continue to work unchanged. Existing `GET /trips/active-for-me` and `POST /trips/{trip_id}/location` are enhanced in-place behind feature flags (`ai_config`).
- **Tenant isolation**: Every `/ai/*` endpoint uses `deps.get_current_user`, `deps.ensure_organization_access`, `deps.scope_organization_query`, `deps.require_organization_manager`, and `deps.require_platform_admin` from `backend/app/deps.py`.

```mermaid
flowchart LR
    subgraph "FastAPI App (backend/app/main.py)"
        R_AI["routers/ai.py<br/>(/ai/*)"]
        R_TRIPS["routers/trips.py<br/>(location hook)"]
        R_REPORTS["routers/reports.py<br/>(platform AI rollups)"]
    end

    subgraph "AI Package (backend/app/ai/)"
        CL["clustering.py"]
        OPT["optimization.py"]
        ETA["eta.py"]
        MAT["matching.py"]
        SAF["safety.py"]
        MON["safety_monitor.py"]
        SCH["schemas.py"]
        CFG["config.py"]
    end

    subgraph "Existing Core"
        DEPS["deps.py (RBAC & Tenant)"]
        ROUTING["routing.py (OSRM)"]
        NOTIF["notification_service.py"]
        DB["database.py / models.py"]
    end

    R_AI --> DEPS
    R_AI --> CL & OPT & ETA & MAT & SAF
    R_TRIPS -->|on GPS ping| SAF
    R_TRIPS -->|ETA lookup| ETA
    MON -->|60s asyncio loop| SAF
    SAF --> NOTIF
    OPT --> ROUTING
    CL & OPT & ETA & MAT & SAF --> DB
```

---

## 2. Python Module Layout (`backend/app/ai/`)

| File | Responsibility | Key Interfaces |
|---|---|---|
| `app/ai/__init__.py` | Package exports & lifespan startup hooks | `start_ai_background_tasks()`, `stop_ai_background_tasks()` |
| `app/ai/config.py` | Default thresholds, feature flags, OSRM/model paths | `AISettings`, `get_org_ai_config(db, org_id, feature)` |
| `app/ai/schemas.py` | Pydantic v2 request/response DTOs for `/ai/*` | `ClusterRunRequest`, `OptimizationRunRequest`, `ETAPredictOut`, etc. |
| `app/ai/clustering.py` | Stage 1 DBSCAN + Stage 2 Haversine K-Means | `cluster_students(students, vehicles, params)` |
| `app/ai/optimization.py` | OR-Tools CVRPTW solver + OSRM `/table/v1/driving` matrix | `run_route_optimization(db, org_id, params)`, `apply_approved_optimization(db, opt_id, approver)` |
| `app/ai/eta.py` | Baseline + scikit-learn RF / XGBoost inference with fallback | `predict_stop_eta(db, trip, target_stop)` |
| `app/ai/matching.py` | Explainable weighted scoring engine for parent-to-van discovery | `recommend_routes(db, query, user)` |
| `app/ai/safety.py` | Polyline deviation, unexpected stop, stale GPS, geofence checks | `evaluate_gps_safety(db, trip, lat, lng, recorded_at)` |
| `app/ai/safety_monitor.py` | `asyncio` background task running every 60s on FastAPI lifespan | `monitor_active_trips_loop()` |
| `app/ai/training/feature_engineering.py` | Leakage-free feature extraction from `TripLocation` + `TripStopEvent` | `build_eta_training_frame(rows)` |
| `app/ai/training/eta_trainer.py` | Temporal-split RF/XGBoost trainer + baseline MAE/RMSE gate | `train_eta_model(data_source, ...)` |
| `app/ai/training/evaluation.py` | MAE, RMSE, MAPE, and baseline comparison report | `evaluate_eta_predictions(y_true, y_pred, y_base)` |
| `app/routers/ai.py` | FastAPI endpoints, RBAC checks, `BackgroundTasks`, `ActivityLog` | `router = APIRouter(prefix="/ai", tags=["ai"])` |

---

## 3. Endpoint Summary Matrix

| Domain | Method & Path | Allowed Roles | Purpose |
|---|---|---|---|
| **Clustering** | `POST /ai/clustering/run` | `fleet_manager`, `organization_admin`, `super_admin`, `admin` | Group students by school destination & pickup coordinates |
| **Optimization** | `POST /ai/optimization/run` | `fleet_manager`, `organization_admin`, `super_admin`, `admin` | Launch async OR-Tools CVRPTW optimization job |
| **Optimization** | `GET /ai/optimization/` | Org manager+ | List optimization proposals for the organization |
| **Optimization** | `GET /ai/optimization/{opt_id}` | Org manager+ | Poll status or retrieve side-by-side comparison & stop sequences |
| **Optimization** | `POST /ai/optimization/{opt_id}/approve` | `fleet_manager`, `organization_admin`, `super_admin`, `admin` | Approve proposal (creates/updates `Route` & `Stop` + `ActivityLog`) |
| **Optimization** | `POST /ai/optimization/{opt_id}/reject` | `fleet_manager`, `organization_admin`, `super_admin`, `admin` | Reject proposal with optional manager reason |
| **ETA** | `GET /ai/eta/predict` | `passenger`, `guardian`, `driver`, Org manager+ | Predict ETA (minutes + confidence band) from live trip to target stop |
| **ETA** | `GET /ai/eta/models` | `super_admin`, `admin`, Org manager+ | List trained ETA models (`ModelMetadata`) and active status |
| **ETA** | `POST /ai/eta/train` | `super_admin`, `admin` | Trigger background ETA model training & evaluation |
| **Matching** | `POST /ai/matching/recommend` | `passenger`, `guardian`, Org manager+ | Rank compatible routes/vans with factor scores & explanations |
| **Safety** | `GET /ai/safety/alerts` | Org manager+ (or `guardian`/`passenger` for own trip summary) | List AI-detected safety alerts (deviation, stale GPS, unexpected stop) |
| **Safety** | `PATCH /ai/safety/alerts/{alert_id}/acknowledge` | Org manager+ | Acknowledge open alert |
| **Safety** | `PATCH /ai/safety/alerts/{alert_id}/resolve` | Org manager+ | Resolve alert with resolution note + `ActivityLog` |
| **Config** | `GET /ai/config` | Org manager+ | Read per-org AI thresholds & feature toggles |
| **Config** | `PATCH /ai/config` | `organization_admin`, `super_admin`, `admin` | Update per-org AI thresholds/toggles |
| **Platform Analytics** | `GET /ai/analytics/platform` | `super_admin`, `admin` | Cross-org coverage, utilization, on-time, & safety summary |

---

## 4. Detailed API Specifications & Schemas

### 4.1 Student Clustering (`POST /ai/clustering/run`)

- **User problem**: Fleet managers onboarding 50–500 students need geographically coherent, capacity-bounded pickup groups per school.
- **Required data**: `StudentTransportProfile` (or explicit student coordinates in payload), `Organization` school coordinates (`lat`, `lng`), and active `Vehicle.capacity` values.

#### Request Schema (`ClusterRunRequest`)
```json
{
  "organization_id": 1,
  "school_org_id": 1,
  "algorithm": "two_stage",
  "target_k": null,
  "dbscan_eps_km": 1.5,
  "dbscan_min_samples": 3,
  "max_route_duration_min": 60,
  "student_ids": null
}
```
- `algorithm`: `"two_stage" | "kmeans" | "dbscan"` (`two_stage` runs DBSCAN outlier/k discovery first, then Haversine K-Means constrained by vehicle capacities).
- `dbscan_eps_km`: `Field(gt=0.1, le=20.0)`.
- `target_k`: optional override (`Field(ge=1, le=100)`).

#### Response Schema (`ClusterRunOut`, `200 OK`)
```json
{
  "algorithm_used": "two_stage_dbscan_kmeans",
  "organization_id": 1,
  "school_org_id": 1,
  "students_total": 42,
  "students_clustered": 40,
  "suggested_k": 4,
  "silhouette_score": 0.61,
  "clusters": [
    {
      "cluster_id": 1,
      "centroid": { "lat": 31.4178, "lng": 74.2162 },
      "student_count": 11,
      "recommended_min_capacity": 12,
      "max_intra_cluster_km": 2.34,
      "estimated_to_school_min": 24,
      "student_ids": [101, 104, 108]
    }
  ],
  "outliers": [
    {
      "passenger_id": 139,
      "lat": 31.5421,
      "lng": 74.1102,
      "nearest_cluster_id": 2,
      "distance_to_nearest_cluster_km": 5.8
    }
  ],
  "warnings": []
}
```
- **Error cases**: `400` if `< 2` geocoded students; `404` if cross-tenant `organization_id` (via `ensure_organization_access`).

---

### 4.2 Intelligent Route Optimization (`POST /ai/optimization/run`, `GET /ai/optimization/{opt_id}`, `POST /ai/optimization/{opt_id}/approve`)

- **User problem**: Nearest-neighbor stop ordering in `demo.py` ignores vehicle capacity, pickup time windows, school arrival deadlines, and max route duration. Fleet managers need OR-Tools CVRPTW proposals they can inspect and approve before live routes change.
- **Required data**: Confirmed `Booking`s or `Cluster` stop groups, `Vehicle` capacities & availability, `Route.school_arrival_deadline`, and OSRM `/table/v1/driving` cost matrix (with Haversine × 1.3 fallback).

#### Request Schema (`OptimizationRunRequest`)
```json
{
  "organization_id": 1,
  "route_ids": [1, 2, 3],
  "vehicle_ids": [1, 2, 3],
  "cluster_assignments": null,
  "school_arrival_deadline": "08:00",
  "pickup_window_tolerance_min": 15,
  "max_route_duration_min": 90,
  "service_time_per_stop_sec": 90,
  "solver_time_limit_sec": 30
}
```

#### Initial Response (`202 Accepted`)
```json
{
  "optimization_id": 14,
  "status": "running",
  "poll_url": "/ai/optimization/14"
}
```

#### Completed Result (`GET /ai/optimization/14`, `200 OK`)
```json
{
  "id": 14,
  "organization_id": 1,
  "status": "proposed",
  "routing_source": "osrm",
  "created_at": "2026-11-25T10:15:00Z",
  "comparison": {
    "original": {
      "total_distance_km": 68.4,
      "total_duration_min": 164,
      "vehicles_used": 3,
      "students_served": 30
    },
    "optimized": {
      "total_distance_km": 54.1,
      "total_duration_min": 131,
      "vehicles_used": 3,
      "students_served": 30
    },
    "distance_saved_km": 14.3,
    "time_saved_min": 33,
    "distance_saved_pct": 20.9
  },
  "proposed_routes": [
    {
      "existing_route_id": 1,
      "route_name": "QIE Route 1 (Optimized)",
      "vehicle_id": 1,
      "vehicle_plate": "LEA-4102",
      "vehicle_capacity": 12,
      "assigned_students": 10,
      "utilization_pct": 83.3,
      "total_distance_km": 17.8,
      "estimated_duration_min": 42,
      "estimated_arrival_at_school": "07:54",
      "geometry": [[31.3633, 74.1733], [31.3901, 74.1754]],
      "stops": [
        {
          "stop_id": 11,
          "name": "Bahria Town Gate",
          "lat": 31.363371,
          "lng": 74.173385,
          "sequence": 0,
          "estimated_arrival_time": "07:12",
          "boardings": 4
        }
      ]
    }
  ],
  "unserved_students": [],
  "constraint_violations": []
}
```

#### Approval Request (`POST /ai/optimization/14/approve`)
```json
{
  "route_overrides": [
    {
      "proposed_route_index": 0,
      "vehicle_id": 1,
      "pickup_time": "07:05",
      "apply": true
    }
  ],
  "approval_note": "Approved for Monday morning rollout"
}
```
- **Approval Behavior**:
  1. Verifies none of the target `existing_route_id` routes have an `active` `Trip` (returns `409 Conflict` mirroring `routes.py:_ensure_route_editable`).
  2. Updates/creates `Route` (`optimization_result_id = 14`) and `Stop` sequences inside a single DB transaction.
  3. Marks `OptimizationResult.status = "approved"`, `approved_by = user.id`, `approved_at = now`.
  4. Writes `ActivityLog(action="ai.optimization.approved", entity_type="optimization_result", entity_id=14, details=...)`.

---

### 4.3 ETA Prediction (`GET /ai/eta/predict`)

- **User problem**: Current `GET /trips/active-for-me` calculates `eta_minutes` via `route_metrics()` (OSRM distance ÷ speed or 25 km/h straight-line fallback) without accounting for intermediate stop dwell times, peak-hour slowdowns, or historical segment speeds.
- **Required data**: Active `Trip` (`last_lat`, `last_lng`, `last_location_at`), ordered `Route.stops`, `TripStopEvent` (completed/current dwell), `Vehicle.vehicle_type`, confirmed booking count, and active `ModelMetadata` (if trained on real data).

#### Query Parameters
`GET /ai/eta/predict?trip_id=42&stop_id=108`

#### Authorization Rules
- `passenger`: Allowed only if passenger has a `confirmed` `Booking` on `trip.route_id` in the same organization.
- `guardian`: Allowed only if linked via `GuardianLink` to a same-org passenger with a `confirmed` `Booking` on `trip.route_id`.
- `driver`: Allowed only for `trip.driver_id == user.id`.
- `Org manager+`: Allowed via `ensure_organization_access`.

#### Response Schema (`ETAPredictOut`, `200 OK`)
```json
{
  "trip_id": 42,
  "stop_id": 108,
  "stop_name": "WAPDA Town locality center",
  "eta_minutes": 14,
  "eta_range_minutes": [11, 18],
  "estimated_arrival_at": "2026-11-25T07:41:00Z",
  "remaining_distance_km": 4.8,
  "remaining_stops_count": 2,
  "prediction_source": "ml_random_forest",
  "model_version": "eta_rf_pilot_v2",
  "data_source": "real_pilot",
  "routing_source": "osrm",
  "gps_freshness_seconds": 12,
  "is_gps_stale": false
}
```
- **Fallback Guarantee**: If no real-data ML model is active (or input falls outside trained bounds), `prediction_source` returns `"osrm_baseline"` or `"haversine_baseline"` with `model_version: null`.
- **Integration with `GET /trips/active-for-me`**: `ActiveTripForPassengerOut` adds optional `eta_range_minutes`, `eta_source`, and `is_gps_stale` fields while preserving `eta_minutes` as an `int | None` for backward compatibility with `govan-app`.

---

### 4.4 Parent-to-Van Matching (`POST /ai/matching/recommend`)

- **User problem**: Parents/guardians in `PassengerDashboard.jsx` currently inspect every route in a flat dropdown without proximity ranking, fare comparison, or compatibility explanations.
- **Required data**: Pickup `(lat, lng)`, `school_org_id`, preferred days `[0..6]`, optional `max_monthly_fare`, `max_walking_distance_m`, `Route`, `Stop`, `Vehicle.capacity`, `Booking` count, `Organization.service_areas`.

#### Request Schema (`MatchRecommendRequest`)
```json
{
  "pickup_lat": 31.4368,
  "pickup_lng": 74.2699,
  "school_org_id": 1,
  "preferred_days": [0, 1, 2, 3, 4],
  "preferred_pickup_time": "07:15",
  "max_monthly_fare": 15000,
  "max_walking_distance_m": 1000,
  "limit": 5
}
```

#### Response Schema (`MatchRecommendOut`, `200 OK`)
```json
{
  "recommendations": [
    {
      "route_id": 3,
      "route_name": "Johar Town – QIE Morning",
      "organization_id": 1,
      "organization_name": "Riphah International University",
      "vehicle_plate": "LEA-4102",
      "vehicle_type": "van",
      "seats_left": 4,
      "vehicle_capacity": 12,
      "fare_per_month": 12000,
      "pickup_time": "07:05",
      "drop_time": "08:00",
      "nearest_stop": {
        "id": 22,
        "name": "WAPDA Town locality center",
        "lat": 31.43688,
        "lng": 74.26998,
        "sequence": 2
      },
      "walking_distance_m": 18,
      "match_score": 0.92,
      "factor_scores": {
        "proximity": 0.98,
        "destination": 1.0,
        "schedule": 1.0,
        "availability": 0.33,
        "fare": 0.80,
        "operator_coverage": 1.0
      },
      "explanation": "Nearest stop 'WAPDA Town locality center' is 18 m away, matches your school and Mon–Fri schedule, has 4 seats left, and is within budget (PKR 12,000/mo)."
    }
  ],
  "total_evaluated_routes": 12,
  "filtered_out_reasons": {
    "full_capacity": 2,
    "beyond_max_walking_distance": 6,
    "different_school": 1
  }
}
```

---

### 4.5 Route Deviation & Safety Alerts (`GET /ai/safety/alerts`, `PATCH /ai/safety/alerts/{id}/resolve`, `GET/PATCH /ai/safety/config`)

- **User problem**: `POST /trips/{trip_id}/location` currently only logs `TripLocation`, sends a 500 m approaching notification, and opens/closes 50 m `TripStopEvent`s. It does not detect off-route driving, unexpected mid-route halts, geofence breaches, or silent/stale GPS devices.
- **Required data**: Active `Trip`, `TripLocation` history (last 5–10 pings), expected `Route` polyline from `routing.route_metrics()`, `Stop` coordinates, and `ai_config` thresholds.

#### Inline Hook on `POST /trips/{trip_id}/location`
1. Persist `TripLocation` and update `trip.last_lat/lng/accuracy/location_at` (existing behavior).
2. Reset `trip.gps_status = "normal"` if previously `"stale"`.
3. Evaluate `safety.evaluate_gps_safety(db, trip, payload.lat, payload.lng, recorded_at)` synchronously (fast NumPy point-to-polyline check, < 5 ms):
   - **Route deviation**: perpendicular distance to route polyline > `deviation_threshold_m` (default `500 m`) AND not within `200 m` of any route stop AND accuracy ≤ `100 m` (avoids false positives from coarse cell-tower fixes).
   - **Unexpected stop**: sliding window of recent `TripLocation` pings spanning ≥ `unexpected_stop_min` (default `5 min`) within a `30 m` cluster AND distance > `200 m` from every route `Stop`.
   - **Geofence breach**: point outside bounding box of route stops + `geofence_buffer_km` (default `5.0 km`).
4. Deduplicate via cooldown (`cooldown_minutes`, default `5 min`) and `Notification.event_key`.
5. Insert `SafetyAlert` row and dispatch `notification_service.notify_users()` to org fleet managers (and optionally guardians/passengers for high-severity events based on org config).

#### `GET /ai/safety/alerts` Response (`200 OK`)
```json
[
  {
    "id": 91,
    "trip_id": 42,
    "route_id": 3,
    "route_name": "Johar Town – QIE Morning",
    "vehicle_plate": "LEA-4102",
    "driver_name": "Driver Tariq",
    "organization_id": 1,
    "alert_type": "route_deviation",
    "severity": "high",
    "status": "open",
    "details": {
      "lat": 31.4581,
      "lng": 74.2912,
      "deviation_meters": 740,
      "accuracy_meters": 15.0,
      "threshold_meters": 500
    },
    "created_at": "2026-11-25T07:22:10Z",
    "resolved_at": null,
    "resolved_by": null
  }
]
```

#### `PATCH /ai/safety/config` Request
```json
{
  "feature": "safety",
  "enabled": true,
  "config": {
    "deviation_threshold_m": 500,
    "unexpected_stop_min": 5,
    "stale_gps_min": 3,
    "geofence_buffer_km": 5.0,
    "cooldown_min": 5,
    "notify_guardians_on_deviation": false
  }
}
```

---

### 4.6 Platform Analytics (`GET /ai/analytics/platform`, Super Admin only)

- **Purpose**: Supports the Super Admin dashboard with cross-organization fleet utilization, optimization adoption, service coverage gaps, ETA error telemetry (real pilot vs baseline), and safety incident rates.

#### Response Schema (`PlatformAIAnalyticsOut`, `200 OK`)
```json
{
  "generated_at": "2026-11-25T10:20:00Z",
  "totals": {
    "organizations": 10,
    "active_vehicles": 20,
    "active_routes": 40,
    "trips_last_30_days": 1120,
    "open_safety_alerts": 3
  },
  "operator_performance": [
    {
      "organization_id": 1,
      "organization_name": "Lahore School Transport Co.",
      "vehicles_count": 6,
      "avg_seat_utilization_pct": 81.4,
      "on_time_rate_pct": 91.2,
      "safety_alerts_per_100_trips": 1.8,
      "optimizations_approved": 4
    }
  ],
  "coverage_summary": {
    "zones_with_high_demand_low_supply": [
      { "area": "Bahria Town", "unserved_requests": 14, "nearest_route_km": 3.4 }
    ]
  },
  "eta_model_health": {
    "active_model_version": "eta_rf_pilot_v2",
    "data_source": "real_pilot",
    "latest_eval_mae_min": 3.2,
    "baseline_mae_min": 5.4
  }
}
```

---

## 5. Model Loading, Caching & Error Handling Strategy

### 5.1 Model Loading & Thread Safety
- **Lazy Singleton Cache**: `app/ai/eta.py` holds `_loaded_model_cache: dict[str, tuple[str, Any]]` keyed by `model_version`. On request, it checks the active `ModelMetadata` row; if the cached version matches, it runs inference in-memory (< 2 ms for scikit-learn RF / XGBoost).
- **Atomic Model Swaps**: `eta_trainer.py` writes new artifacts to a temp file (`eta_rf_vX.joblib.tmp`), validates load + dummy prediction, renames atomically, updates `ModelMetadata.is_active = True` inside a DB transaction, and clears the cache.
- **No Unpickling Untrusted Files**: Model paths are restricted strictly to `app/ai/models/` and loaded only from DB-registered `ModelMetadata.file_path` records created by `eta_trainer.py`.

### 5.2 OSRM Distance Matrix Caching
- Extend `app/routing.py` to support OSRM `/table/v1/driving` for optimization matrices.
- Cache matrices by rounded coordinate hash (`round(lat, 5), round(lng, 5)`) with a 24-hour TTL (SQLite table or bounded LRU cache) to respect OSRM usage policies and avoid repeated network hops during OR-Tools runs.

### 5.3 Testing Strategy for Backend AI Endpoints

| Layer | Test Scope (`backend/tests/test_ai_*.py`) |
|---|---|
| `test_ai_clustering.py` | DBSCAN outlier detection, Haversine K-Means capacity splitting, `< 2` students edge case, cross-tenant `404` |
| `test_ai_optimization.py` | OR-Tools CVRPTW feasibility on 6-stop/2-vehicle fixture, capacity & arrival deadline enforcement, approval transaction + `409` on active trip + `ActivityLog` entry |
| `test_ai_eta.py` | Baseline fallback when no model exists, mocked RF inference, temporal split validation, coordinate/distance validation errors (`422`) |
| `test_ai_matching.py` | Deterministic score ordering, capacity exclusion (`seats_left == 0`), school mismatch filtering, explanation string verification |
| `test_ai_safety.py` | Point-to-polyline deviation (>500 m vs <500 m), accuracy filter (>100 m ignored), cooldown dedup, stale GPS background sweep |

### 5.4 Known Backend Constraints & Mitigations
1. **SQLite Write Concurrency**: Running `safety_monitor.py` alongside high-frequency GPS pings on SQLite can hit `database is locked` if long transactions occur. Mitigation: keep optimization solver runs purely in-memory before opening a brief DB write session, and configure SQLite `busy_timeout` / WAL mode in production or migrate to PostgreSQL.
2. **Single-Worker Limitation**: The `asyncio` 60-second `safety_monitor` loop and process-local model cache assume a single Uvicorn worker for MVP. Multi-worker production deployments must move the periodic loop to a singleton worker/APScheduler leader lock or Celery beat.
3. **Existing `seed.py` Time Format Bug**: During inspection, `backend/seed.py` uses `"8:00 AM"` while `notification_service.py` and `reports.py` expect 24-hour `"HH:MM"` (`time.fromisoformat`). New AI modules must normalize or validate `"HH:MM"` strictly via Pydantic so optimization deadlines never silently fail.
