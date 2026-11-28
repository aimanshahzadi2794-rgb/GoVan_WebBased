# GoVan AI Integration Architecture

> **Document type:** Architecture Plan (documentation only — no code modifications)
> **Version:** 1.0
> **Date:** 2026-11-25
> **Author:** AI Solutions Architect

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Current System Inventory](#2-current-system-inventory)
3. [AI Feature A — Student Clustering](#3-ai-feature-a--student-clustering)
4. [AI Feature B — Intelligent Route Optimization](#4-ai-feature-b--intelligent-route-optimization)
5. [AI Feature C — ETA Prediction](#5-ai-feature-c--eta-prediction)
6. [AI Feature D — Parent-to-Van Matching](#6-ai-feature-d--parent-to-van-matching)
7. [AI Feature E — Route Deviation & Safety Alerts](#7-ai-feature-e--route-deviation--safety-alerts)
8. [Backend Module Architecture](#8-backend-module-architecture)
9. [Background Job Architecture](#9-background-job-architecture)
10. [Model Loading & Inference Strategy](#10-model-loading--inference-strategy)
11. [Database Changes](#11-database-changes)
12. [Implementation Roadmap](#12-implementation-roadmap)

---

## 1. Executive Summary

GoVan is a working modular-monolith platform (FastAPI + SQLAlchemy + React) with multi-tenant organization support, RBAC, trip lifecycle management, GPS tracking, notifications, and reporting. A demo router already contains prototype implementations of K-means clustering, nearest-neighbor route optimization, and routing-based ETA.

This document designs a **production-grade AI intelligence layer** that:
- Replaces demo prototypes with proper, testable, modular AI services
- Adds five interconnected capabilities: clustering, optimization, ETA prediction, matching, and safety alerts
- Integrates into the existing FastAPI monolith as a new `app/ai/` Python package
- Maintains full backward compatibility with existing endpoints and database schema
- Prioritizes free/open-source tools (scikit-learn, Google OR-Tools, OSRM)
- Keeps humans in the loop — fleet managers approve AI recommendations before activation

### System Context Diagram

```mermaid
flowchart TD
    subgraph Users
        FM["Fleet Manager"]
        PA["Parent / Guardian"]
        DR["Driver"]
        SA["Super Admin"]
    end

    subgraph GoVan Platform
        FE["React Frontends<br/>(admin-web, govan-app)"]
        API["FastAPI Backend"]
        AI["AI Intelligence Layer<br/>(app/ai/)"]
        DB["SQLite / PostgreSQL"]
        OSRM["OSRM Routing Service"]
    end

    FM --> FE
    PA --> FE
    DR --> FE
    SA --> FE
    FE --> API
    API --> AI
    AI --> DB
    AI --> OSRM
    API --> DB
```

---

## 2. Current System Inventory

### 2.1 Database Schema (15 ORM models)

| Model | Key Fields | Relationships |
|---|---|---|
| `Organization` | id, name, type (school/university/company/fleet_owner), contact_email, is_active | → users, vehicles, routes |
| `User` | id, name, email, hashed_password, role (7 roles), organization_id, vehicle_id, license_*, phone | → organization, guardian_links, passenger_links, vehicle, password_reset_tokens |
| `PasswordResetToken` | id, user_id, token_hash, expires_at, used_at, created_at | → user |
| `GuardianLink` | id, guardian_id, passenger_id, relationship_label | → guardian (User), passenger (User) |
| `Vehicle` | id, plate_number, model, vehicle_type, fuel_type, ownership_type, capacity, odometer_km, insurance/fitness/permit_expiry, next_service_due, status, organization_id | → organization, driver_user, routes, maintenance_records |
| `Route` | id, name, pickup_time, drop_time, days_of_week, valid_from/to, organization_id, vehicle_id | → organization, vehicle, stops, trips, bookings |
| `Stop` | id, route_id, name, lat, lng, sequence | → route |
| `Trip` | id, route_id, driver_id, status (scheduled/active/completed), started_at, ended_at, last_lat/lng/accuracy/location_at | → route, driver, locations, stop_events |
| `TripLocation` | id, trip_id, lat, lng, recorded_at | → trip |
| `TripStopEvent` | id, trip_id, stop_id, arrived_at, departed_at | → trip, stop |
| `Booking` | id, passenger_id, route_id, boarding_stop_id, dropoff_stop_id, status (confirmed/cancelled) | → passenger, route, boarding_stop, dropoff_stop |
| `EmergencyAlert` | id, raised_by_id, trip_id, lat, lng, status (open/resolved) | → raised_by, trip |
| `Notification` | id, user_id, title, message, event_type, trip_id, alert_id, event_key, read_at | (dedup by event_key) |
| `MaintenanceRecord` | id, vehicle_id, title, category, status, due_at, completed_at, odometer_km, cost, notes | → vehicle |
| `ActivityLog` | id, actor_id, organization_id, action, entity_type, entity_id, details (JSON) | → actor, organization |

*Current API Surface:* `backend/app/main.py` mounts **16 domain routers** (`auth`, `vehicles`, `drivers`, `routes`, `trips`, `bookings`, `alerts`, `notifications`, `maintenance`, `geocode`, `demo`, `users`, `organizations`, `reports`, `guardian`, `audit`) plus `GET /health`. Persistence defaults to SQLite (`backend/govan.db`) via `Base.metadata.create_all` and `ensure_sqlite_schema()` (no Alembic migrations yet).

### 2.2 RBAC Roles

| Role | Scope | Current Permissions |
|---|---|---|
| `super_admin` | Platform-wide | Full CRUD on all entities across all organizations |
| `admin` | Platform-wide (legacy) | Same as super_admin (migration target) |
| `organization_admin` | Single org | Manage routes, vehicles, drivers, users within own organization |
| `fleet_manager` | Single org | Manage routes, trips, vehicles, drivers within own organization |
| `driver` | Own trips | Start/end trips, update GPS location, mark stops reached |
| `passenger` | Own bookings | Create/cancel bookings, view active trips on booked routes |
| `guardian` | Linked passengers | View linked passengers' active trips and notifications |

### 2.3 Existing Routing & Geo Infrastructure

- **`geo.py`**: Haversine distance (km), route distance summation, estimated duration at 25 km/h constant
- **`routing.py`**: OSRM adapter with LRU cache (256 entries), traffic scenario multipliers (low=1.0, moderate=1.2, heavy=1.5), graceful fallback to straight-line when OSRM unavailable
- **`notification_service.py`**: Notify users/guardians/trip-audience, delayed trip detection (>10 min), idempotent via event_key dedup

### 2.4 Existing Demo Prototypes (to be superseded)

| Demo Feature | Current Implementation | Limitations |
|---|---|---|
| K-means clustering | Manual 3-cluster K-means in `demo.py` | Hardcoded k=3, no Haversine-aware distance, no school/destination constraint, coupled to demo org |
| Route comparison | Nearest-neighbor stop ordering | Not an optimizer; no capacity/time-window constraints; no OR-Tools |
| ETA estimation | Routing-based (OSRM distance / speed) | No ML model; ignores time-of-day, historical patterns, dwell times |
| GPS simulation | In-memory tick-based linear interpolation | Useful for demo; not an AI feature |
| Smart scheduling | Resource conflict detection | Greedy scan; no optimization of driver/vehicle assignment |

### 2.5 Gap Analysis

| Capability | Exists | AI Layer Needed |
|---|---|---|
| Student clustering by geography + destination | No (demo prototype only) | ✅ Feature A |
| Route optimization with capacity/time constraints | No (nearest-neighbor only) | ✅ Feature B |
| ML-based ETA prediction | No (routing-based only) | ✅ Feature C |
| Parent-to-van matching engine | No | ✅ Feature D |
| Route deviation detection | No | ✅ Feature E |
| Unexpected stop detection | No | ✅ Feature E |
| Stale GPS alert | No | ✅ Feature E |
| Background task execution | No (all synchronous) | ✅ Infrastructure |
| Model versioning / metadata | No | ✅ Infrastructure |
| Student pickup profiles, fares, & org coordinates | No (`User`/`Route`/`Organization` lack geo/fare fields) | ✅ Schema Extensions |

*Cross-reference:* See [AI_API_DESIGN.md](./AI_API_DESIGN.md) for endpoint contracts, [AI_FRONTEND_WORKFLOWS.md](./AI_FRONTEND_WORKFLOWS.md) for React UI workflows (`admin-web` & `govan-app`), and [AI_SECURITY_REVIEW.md](./AI_SECURITY_REVIEW.md) for RBAC, child location privacy, and audit controls.

---

## 3. AI Feature A — Student Clustering

### 3.1 User Problem

A fleet manager adding a new school organization needs to group 50–500 students into route clusters. Students live across a city; manually drawing route boundaries is error-prone, slow, and suboptimal. The fleet manager needs algorithmically suggested groups that respect geographic proximity AND shared school destinations.

### 3.2 Algorithm Design

#### When to use K-Means

- Known fleet size → known number of routes → known k
- Desire for roughly equal-sized clusters
- Fast, deterministic, easy to explain

#### When to use DBSCAN

- Unknown natural grouping count
- Irregular student density (some neighborhoods dense, others sparse)
- Need to identify outlier students who don't fit any cluster
- Variable cluster sizes acceptable

#### Recommended: **Two-stage approach**

1. **Stage 1 — DBSCAN** to discover natural geographic neighborhoods, identify outliers, and suggest a starting k
2. **Stage 2 — K-Means (Haversine-aware)** with k informed by Stage 1 and constrained by vehicle count, to produce balanced assignments

### 3.3 Algorithm Details

#### Inputs

| Input | Source | Notes |
|---|---|---|
| Student pickup coordinates (lat, lng) | `Booking.boarding_stop` → `Stop.lat, Stop.lng` or new `StudentAddress` table | Must be geocoded; use Nominatim/manual entry |
| School destination coordinates | `Organization.lat, Organization.lng` (new fields) or last stop on route | Group by destination before clustering |
| Vehicle count and capacities | `Vehicle.capacity` for org vehicles | Constrains k and cluster max size |
| Maximum route duration | Config parameter (e.g., 60 min) | Post-clustering validation |

#### Outputs

| Output | Description |
|---|---|
| Cluster assignments | `{student_id: cluster_id}` |
| Cluster centroids | `{cluster_id: (lat, lng)}` |
| Outlier students | Students not fitting any cluster (DBSCAN noise points) |
| Suggested route count | DBSCAN natural cluster count as recommendation |
| Cluster quality metrics | Silhouette score, intra-cluster distances |

#### Constraints

- Students sharing a destination school should be clustered together (pre-group by school)
- No cluster should exceed the largest available vehicle capacity
- Each cluster centroid should have a road-network reachable path to the school within the max route duration
- Haversine distance metric (not Euclidean on raw lat/lng)

#### Algorithm: Haversine-aware K-Means

```
1. Pre-group students by school_destination_id
2. For each school group:
   a. If group size ≤ max_vehicle_capacity: single cluster
   b. Else:
      - k = ceil(group_size / target_vehicle_capacity)
      - Run K-Means with Haversine distance matrix (scikit-learn + haversine custom metric)
      - Validate: each cluster_size ≤ max_vehicle_capacity
      - If violated: increment k and re-run
3. Return cluster assignments + centroids + quality metrics
```

#### Algorithm: DBSCAN Discovery

```
1. Convert lat/lng to radians
2. Run DBSCAN with eps (in km, converted to radians) = 1.5 km, min_samples = 3
3. Use haversine metric via sklearn BallTree
4. Report natural clusters, noise points, cluster sizes
5. Suggest k = number_of_clusters found
```

### 3.4 Backend Integration

- **Module**: `app/ai/clustering.py`
- **Endpoint**: `POST /ai/clustering/run`
- **Dependencies**: scikit-learn, numpy

### 3.5 Testing Strategy

| Test Type | Description |
|---|---|
| Unit test | Known 2D point arrangements → expected cluster assignments |
| Property test | Output cluster sizes ≤ vehicle capacity constraint |
| Integration test | Full endpoint with seeded students → valid JSON response |
| Edge cases | 0 students, 1 student, all students at same point, single vehicle |

### 3.6 Known Limitations

- Clustering uses straight-line or road distance; actual pickup route feasibility requires Feature B validation
- Geocoded student addresses may have accuracy variance
- Optimal k depends on vehicle availability which changes over time
- Synthetic dataset addresses are simulated; real pilot data needed to validate cluster quality

---

## 4. AI Feature B — Intelligent Route Optimization

### 4.1 User Problem

After students are clustered into route groups, the fleet manager needs optimal stop ordering and vehicle assignment. Current nearest-neighbor ordering does not respect time windows, vehicle capacity, driver shift limits, or school arrival deadlines. The fleet manager needs to compare the AI-suggested route against the current route and approve/reject before activation.

### 4.2 Algorithm Design

**Tool: Google OR-Tools (Capacitated Vehicle Routing Problem with Time Windows — CVRPTW)**

### 4.3 Workflow

```mermaid
sequenceDiagram
    participant FM as Fleet Manager
    participant UI as Admin Dashboard
    participant API as FastAPI
    participant AI as AI Optimizer
    participant OSRM as OSRM Service
    participant DB as Database

    FM->>UI: Click "Optimize Routes"
    UI->>API: POST /ai/optimization/run
    API->>DB: Load students, vehicles, stops, constraints
    API->>OSRM: Fetch distance/duration matrix
    API->>AI: Run OR-Tools CVRPTW
    AI-->>API: Return optimized solution
    API->>DB: Save as OptimizationResult (status=proposed)
    API-->>UI: Return comparison (original vs optimized)
    UI-->>FM: Show side-by-side comparison
    FM->>UI: Approve / Reject / Modify
    UI->>API: POST /ai/optimization/{id}/approve
    API->>DB: Create/update Routes and Stops from approved result
    API->>DB: Log to ActivityLog
    API-->>UI: Confirmation
```

### 4.4 OR-Tools Model Specification

#### Decision Variables
- Assignment of students to vehicles
- Ordering of stops per vehicle route
- Arrival time at each stop

#### Inputs

| Input | Source | Constraint |
|---|---|---|
| Student pickup locations | Stops with confirmed bookings | Each student visited exactly once |
| School destination(s) | Organization location or route terminal stop | All routes end here |
| Vehicle capacities | `Vehicle.capacity` | Route passenger count ≤ capacity |
| Distance/duration matrix | OSRM API or Haversine fallback | NxN matrix for N pickup points + depot(s) |
| Pickup time windows | `Route.pickup_time` ± tolerance | Student must be picked up within window |
| School arrival deadline | Config per school (e.g., 08:00) | All students arrive by deadline |
| Max route duration | Config (e.g., 90 min) | No single route exceeds this |
| Driver availability | Driver shift schedule (new data) | Optional: driver can only serve certain time ranges |

#### Outputs

| Output | Description |
|---|---|
| Route assignments | `{vehicle_id: [ordered_stop_ids]}` |
| Estimated arrival times | Per-stop ETA within the optimized route |
| Total distance / duration | For each route and total fleet |
| Comparison metrics | Distance saved, time saved, utilization % vs current |
| Feasibility report | Any constraint violations or unserved students |
| Confidence label | Whether road-network or straight-line distances were used |

#### OR-Tools Configuration

```
Model: RoutingIndexManager + RoutingModel
Strategy: PATH_CHEAPEST_ARC (initial solution)
Metaheuristic: GUIDED_LOCAL_SEARCH (improvement)
Time limit: 30 seconds (configurable)
Dimension: "Capacity" (cumulative, vehicle max)
Dimension: "Time" (cumulative, with time windows and slack)
Transit callback: Distance matrix from OSRM
```

### 4.5 Distance Matrix Construction

```
For N pickup points + 1 school destination:
1. Build N+1 coordinate list
2. Query OSRM /table/v1/driving endpoint for NxN duration matrix
3. If OSRM unavailable: fall back to Haversine * road_factor (1.3)
4. Cache matrix for 24 hours (coordinates don't change frequently)
5. Label the routing_source ("osrm" vs "haversine_estimated")
```

> [!WARNING]
> Public OSRM table API has usage limits. For production, self-host an OSRM instance with Pakistan/Punjab OSM extract.

### 4.6 Backend Integration

- **Module**: `app/ai/optimization.py`
- **Endpoint**: `POST /ai/optimization/run`, `POST /ai/optimization/{id}/approve`, `GET /ai/optimization/{id}`
- **Dependencies**: ortools, numpy

### 4.7 Testing Strategy

| Test Type | Description |
|---|---|
| Unit test | Known small problem (5 stops, 2 vehicles) → verify feasibility and constraint satisfaction |
| Comparison test | Optimized solution total distance ≤ original (or equal for trivial cases) |
| Timeout test | Solver returns best-found solution within time limit |
| Infeasibility test | Too many students for available capacity → clean error report |
| Integration test | Full endpoint with demo data → valid approved route creation |

### 4.8 Known Limitations

- OSRM provides fastest-route durations, not actual traffic-aware travel times
- Solver quality depends on time limit; 30s may not find global optimum for large instances
- Student addresses change rarely but new enrollments require re-optimization
- Road network data is from OSM; construction, closures, or one-way changes may cause stale results

---

## 5. AI Feature C — ETA Prediction

### 5.1 User Problem

Parents need accurate arrival predictions for their child's pickup stop. The current system uses straight-line or OSRM routing distance divided by constant speed — this ignores time-of-day patterns, historical delays, dwell times at stops, and traffic conditions. An ML-based ETA would improve predictions as historical trip data accumulates.

### 5.2 Data Requirements & Realistic Assessment

> [!IMPORTANT]
> The synthetic dataset contains simulated GPS trajectories, not observed real-world travel. Any model trained on synthetic data will reflect the simulation parameters, NOT actual Lahore traffic patterns. The architecture must support retraining on real pilot data before making accuracy claims.

### 5.3 Model Evaluation Plan

#### Candidate Models

| Model | Pros | Cons | When to Use |
|---|---|---|---|
| **Baseline (routing-based)** | No training needed; works from day 1; interpretable | Ignores time-of-day, historical patterns; constant speed assumption | Always available as fallback and comparison target |
| **Random Forest** | Handles non-linear features; robust to outliers; feature importance for explainability; no hyperparameter sensitivity | May overfit on small datasets; slower inference than XGBoost for large forests | Early stage with moderate data (1K–50K trips); when explainability is a priority |
| **XGBoost** | Best accuracy on tabular data; fast training and inference; built-in regularization; handles missing values | Requires careful tuning; less interpretable than RF without SHAP; needs sufficient training data | Later stage with 50K+ real trips; when prediction accuracy is the primary objective |

#### Recommended: **Staged deployment**

1. **Phase 1 (Day 1)**: Routing-based baseline (already exists via OSRM)
2. **Phase 2 (After 1K real trips)**: Random Forest trained on accumulated trip data; compare MAE against baseline
3. **Phase 3 (After 50K real trips)**: XGBoost evaluation; deploy only if statistically significant improvement over RF

### 5.4 Feature Engineering

| Feature | Source | Type |
|---|---|---|
| `remaining_distance_km` | OSRM from current position to target stop | Continuous |
| `remaining_stops_count` | Count of stops between current position and target | Integer |
| `hour_of_day` | From current timestamp | Cyclical (sin/cos encoded) |
| `day_of_week` | From current timestamp | Categorical (0–6) |
| `is_peak_hour` | 07:00–09:00 and 13:00–15:00 for Lahore school hours | Binary |
| `historical_avg_segment_time` | Average time for this route segment from past trips | Continuous |
| `current_dwell_at_stop` | If vehicle is at a stop, seconds already dwelling | Continuous |
| `stops_already_visited` | Fraction of route completed | Continuous (0–1) |
| `vehicle_type` | van, bus, car | Categorical |
| `route_total_distance_km` | Total route distance | Continuous |
| `passenger_count_boarded` | Number of confirmed bookings on this route | Integer |
| `weather_category` | (Future: API integration) | Categorical |

#### Target Variable

`actual_travel_time_minutes` = Time from GPS observation to actual arrival at the target stop (computed from `TripStopEvent.arrived_at` - `TripLocation.recorded_at`)

### 5.5 Training Pipeline

```mermaid
flowchart LR
    A["Trip History<br/>(TripLocation + TripStopEvent)"] --> B["Feature Extraction"]
    B --> C["Train/Test Split<br/>(temporal, not random)"]
    C --> D["Train Models<br/>(RF, XGBoost)"]
    D --> E["Evaluate<br/>(MAE, RMSE, MAPE)"]
    E --> F["Compare vs Baseline"]
    F --> G{"ML better?"}
    G -->|Yes| H["Save Model + Metadata"]
    G -->|No| I["Keep Baseline"]
    H --> J["Serve via /ai/eta/predict"]
```

> [!CAUTION]
> Use **temporal split** (train on weeks 1–N, test on week N+1), never random split, to avoid data leakage from time-correlated features.

#### Synthetic (`govan_dataset/`) vs. Real Pilot Data & Google Colab Policy

- **Strict Isolation**: `govan_dataset/synthetic/` (5,000 simulated trips, 100,000 GPS points) is used **only** for offline pipeline verification, schema/feature-engineering tests, and benchmark comparisons (never loaded into the production database or mixed with `govan_dataset/real_pilot/`).
- **No Synthetic Accuracy Claims**: Every `ModelMetadata` row carries `data_source` (`"synthetic"` | `"real_pilot"` | `"production"`). Models trained on `govan_dataset/synthetic/` are tagged `data_source="synthetic"` and blocked from production auto-activation (`is_active` defaults to `False` for synthetic models) because simulated speeds (12–36 km/h uniform draws) do not capture real Lahore traffic.
- **Google Colab Usage**: Offline training / hyperparameter search on anonymized or synthetic tabular extracts can optionally run on free Google Colab runtimes, exporting versioned `.joblib` artifacts + evaluation JSON back to `app/ai/models/`. Never upload unanonymized real student names, guardian links, or precise home coordinates to Colab.

### 5.6 Backend Integration

- **Module**: `app/ai/eta.py`
- **Endpoint**: `GET /ai/eta/predict?trip_id=X&stop_id=Y`
- **Model storage**: `app/ai/models/` directory (joblib serialized)
- **Dependencies**: scikit-learn, xgboost (optional phase 3), joblib, numpy

### 5.7 Testing Strategy

| Test Type | Description |
|---|---|
| Unit test | Known feature vector → expected prediction (mocked model) |
| Baseline comparison | ML MAE < baseline MAE on test set (or don't deploy) |
| Regression test | Model reload from disk → same predictions |
| Synthetic test | Train on synthetic data → verify pipeline works end-to-end (do NOT claim accuracy) |
| Integration test | Full endpoint → valid response with ETA + confidence interval |

### 5.8 Known Limitations

- **Synthetic data limitation**: Models trained on simulated GPS cannot predict real-world delays
- No real-time traffic feed; time-of-day is a proxy
- ETA accuracy degrades for first/last stops (less data for new routes)
- Cold-start: new routes with no history fall back to routing-based estimate
- Retraining schedule: recommend weekly retraining as trip volume grows

---

## 6. AI Feature D — Parent-to-Van Matching

### 6.1 User Problem

A parent registers their child and needs to find the best available transport option. Currently, they would need to browse all routes manually. An intelligent matching system should recommend ranked van/route options based on proximity, schedule compatibility, available seats, and fare.

### 6.2 Algorithm Design

**Approach: Explainable rule-based scoring engine** (not deep learning)

> [!NOTE]
> Deep learning is inappropriate here. The matching criteria are well-defined business rules (distance, schedule, capacity, fare). A weighted scoring function is interpretable, debuggable, and doesn't require training data. Parents and fleet managers can understand WHY a match was recommended.

### 6.3 Scoring Function

```
match_score(parent, route) = Σ (weight_i × normalized_score_i)

Factors:
1. proximity_score     = max(0, 1 - (walking_distance_to_nearest_stop / max_walking_distance))
   weight: 0.30

2. destination_score   = 1.0 if route ends at child's school, else 0.0
   weight: 0.25

3. schedule_score      = 1.0 if route days ⊇ parent's preferred days, else overlap_fraction
   weight: 0.15

4. availability_score  = max(0, 1 - (confirmed_bookings / vehicle_capacity))
   weight: 0.15

5. fare_score          = max(0, 1 - (route_fare / parent_max_budget))  [if fare data exists]
   weight: 0.10

6. operator_score      = 1.0 if operator service area covers pickup, else 0.0
   weight: 0.05
```

### 6.4 Inputs & Outputs

#### Inputs

| Input | Source |
|---|---|
| Parent's child pickup location (lat, lng) | Registration form / address geocoding |
| Child's school destination | Organization linked to child's passenger account |
| Parent's preferred schedule (days) | Registration preference |
| Parent's max budget (optional) | Registration preference |
| Max walking distance to stop | Config (default: 1.0 km) |

#### Outputs

| Output | Description |
|---|---|
| Ranked route recommendations | Top-N routes sorted by match_score |
| Per-route breakdown | Individual factor scores for transparency |
| Nearest stop per route | The closest stop to the child's pickup location |
| Walking distance to stop | Meters from child's location to nearest stop |
| Available seats | Current confirmed bookings vs capacity |
| Match explanation | Human-readable reason: "This route stops 350m from your location, has 4 seats available, and arrives at <school> by 8:00 AM" |

### 6.5 Backend Integration

- **Module**: `app/ai/matching.py`
- **Endpoint**: `POST /ai/matching/recommend`
- **No dependencies beyond existing**: Uses `geo.py` Haversine, existing Route/Stop/Booking queries

### 6.6 Testing Strategy

| Test Type | Description |
|---|---|
| Unit test | Known student location + routes → expected ranking order |
| Edge cases | No matching routes, all routes full, school not served |
| Weight sensitivity | Verify proximity outweighs fare in ranking |
| Integration test | Full endpoint with seeded data → valid ranked results |

### 6.7 Known Limitations

- Fare data not currently in the schema (would need `Route.fare_per_month` or similar field)
- Operator service areas not geofenced (would need polygon or radius definition)
- Walking distance is straight-line; actual walking paths may be longer
- Does not account for route timing precision (e.g., child available at 7:15 but route picks up at 6:45)

---

## 7. AI Feature E — Route Deviation & Safety Alerts

### 7.1 User Problem

Fleet managers and parents need real-time alerts when a vehicle deviates from its planned route, makes unexpected stops, experiences GPS signal loss, or is significantly delayed. These are safety-critical features for child transport.

### 7.2 Alert Types & Detection Methods

### Rule-Based Alerts (Phase 1 — Implement First)

| Alert Type | Detection Method | Threshold | Priority |
|---|---|---|---|
| **Route deviation** | Compare current GPS (lat, lng) against expected route geometry corridor | > 500m from nearest point on route polyline | HIGH |
| **Unexpected stop** | Vehicle stationary (speed < 2 km/h) for > 5 min at a location not matching any route stop | Duration > 5 min AND distance > 200m from any stop | MEDIUM |
| **Delayed pickup** | Trip not started by `route.pickup_time + threshold` | > 10 min past scheduled pickup (already partially implemented) | HIGH |
| **Stale GPS** | No `TripLocation` update received for active trip within threshold | > 3 min since last update | HIGH |
| **Long dwell** | Vehicle at a stop for unusually long time | > 10 min at a stop (already partially implemented via `TripStopEvent.long_stop`) | MEDIUM |
| **Driver trip status** | Trip status is "scheduled" but scheduled start time has passed | > 15 min past pickup_time AND status still "scheduled" | MEDIUM |
| **Geofence breach** | Vehicle leaves the organization's operational area | Outside bounding box of all route stops + 5km buffer | HIGH |

### ML-Based Anomaly Detection (Phase 3 — After Sufficient Real Data)

| Alert Type | Method | Required Data |
|---|---|---|
| **Anomalous route pattern** | Isolation Forest on trip trajectory features | 1000+ completed trips on the route |
| **Unusual dwell distribution** | Statistical process control on per-stop dwell times | 500+ stop events per stop |
| **Speed anomaly** | Z-score on segment speeds vs historical distribution | 1000+ GPS segments |

### 7.3 Route Deviation Algorithm

```
For each GPS update (lat, lng) on an active trip:
1. Retrieve route geometry (polyline from OSRM or straight-line segments)
2. Find the minimum perpendicular distance from (lat, lng) to any segment of the polyline
3. If min_distance > DEVIATION_THRESHOLD_METERS:
   a. Check if vehicle is at a known stop (within STOP_RADIUS)
   b. If not at a known stop → trigger ROUTE_DEVIATION alert
   c. Apply cooldown: don't re-alert for same trip within 5 minutes
4. Record deviation distance in trip metadata for fleet analytics
```

### 7.4 Stale GPS Detection

```
Background job (runs every 60 seconds):
1. Query all trips with status = "active"
2. For each active trip:
   a. If last_location_at is NULL or (now - last_location_at) > STALE_GPS_THRESHOLD:
      - Create STALE_GPS notification for fleet manager
      - Mark trip with gps_status = "stale"
3. When next GPS update arrives:
   - Clear gps_status flag
   - Optionally notify that GPS has recovered
```

### 7.5 Backend Integration

- **Module**: `app/ai/safety.py`
- **Background task**: `app/ai/safety_monitor.py` (periodic background worker)
- **Endpoints**:
  - `GET /ai/safety/alerts` — list AI-generated safety alerts
  - `PATCH /ai/safety/alerts/{id}/resolve` — mark resolved
  - `GET /ai/safety/config` — view thresholds
  - `PATCH /ai/safety/config` — update thresholds (admin only)
- **Dependencies**: numpy (for point-to-line distance), shapely (optional, for geofencing)

### 7.6 Testing Strategy

| Test Type | Description |
|---|---|
| Unit test | Known GPS point + route geometry → correct deviation distance |
| Threshold test | GPS just inside/outside threshold → correct alert/no-alert |
| Cooldown test | Multiple deviations within cooldown → single alert |
| Stale GPS test | Mocked time progression → alert fires after threshold |
| Integration test | Simulated GPS stream with deviation → alert appears in API |

### 7.7 Known Limitations

- Route geometry accuracy depends on OSRM/OSM data quality
- Urban canyons and GPS multipath can cause false deviation alerts (mitigated by threshold + cooldown)
- Stale GPS may be caused by poor mobile signal, not safety issues (alert should inform, not alarm)
- ML anomaly detection requires substantial real trip history; not feasible with synthetic data

---

## 8. Backend Module Architecture

### 8.1 Proposed Directory Structure

```
backend/app/
├── ai/
│   ├── __init__.py              # Package init, exports
│   ├── clustering.py            # Student clustering (K-Means, DBSCAN)
│   ├── optimization.py          # Route optimization (OR-Tools CVRPTW)
│   ├── eta.py                   # ETA prediction (baseline + ML)
│   ├── matching.py              # Parent-to-van matching (rule-based scoring)
│   ├── safety.py                # Route deviation & safety alert detection
│   ├── safety_monitor.py        # Background safety monitoring worker
│   ├── schemas.py               # Pydantic schemas for AI endpoints
│   ├── config.py                # AI feature configuration & thresholds
│   ├── training/
│   │   ├── __init__.py
│   │   ├── eta_trainer.py       # ETA model training pipeline
│   │   ├── feature_engineering.py  # Feature extraction from trip data
│   │   └── evaluation.py        # Model evaluation & comparison
│   └── models/                  # Serialized ML models (gitignored)
│       ├── .gitkeep
│       └── eta_rf_v1.joblib     # Example: trained Random Forest
├── routers/
│   ├── ai.py                    # NEW: AI feature API router
│   └── ... (existing routers unchanged)
├── ... (existing files unchanged)
```

### 8.2 Router Registration

```python
# In main.py — add one line:
from .routers import ai
app.include_router(ai.router)
```

### 8.3 Error Handling

All AI endpoints follow consistent error patterns:

| Scenario | HTTP Status | Response |
|---|---|---|
| AI feature disabled | 503 | `{"detail": "Feature not configured"}` |
| Insufficient data for clustering | 400 | `{"detail": "Need at least 2 students with pickup locations"}` |
| Optimization infeasible | 422 | `{"detail": "...", "unserved_students": [...], "violations": [...]}` |
| Model not trained | 503 | `{"detail": "ETA model not yet trained; using routing-based fallback"}` |
| OSRM timeout | 200 (degraded) | Response with `routing_source: "haversine_fallback"` warning |
| Invalid coordinates | 422 | Standard Pydantic validation error |

---

## 9. Background Job Architecture

### 9.1 Approach

For the MVP, use **FastAPI BackgroundTasks** and an **in-process periodic loop** (via `asyncio`) rather than introducing Celery/Redis:

| Job | Trigger | Frequency |
|---|---|---|
| Safety monitor (stale GPS, overdue trips) | Periodic | Every 60 seconds |
| ETA model retraining | Manual or scheduled | Weekly (or on-demand via admin endpoint) |
| Optimization (long-running) | On-demand | Per fleet manager request (async, return job ID) |
| Route deviation check | Per GPS update | On every `POST /trips/{id}/location` |

### 9.2 Long-Running Job Pattern

For optimization tasks that may take 30+ seconds:

```
1. POST /ai/optimization/run → Returns {job_id, status: "running"}
2. Background task executes OR-Tools solver
3. Result saved to OptimizationResult table
4. GET /ai/optimization/{job_id} → Returns result when ready
5. Frontend polls GET every 3 seconds until status = "completed" or "failed"
```

### 9.3 Future Scale-Out

When SQLite is replaced with PostgreSQL and traffic increases:
- Replace in-process periodic loop with APScheduler or Celery + Redis
- Replace polling with WebSocket notifications for job completion
- Move model training to a separate worker process

---

## 10. Model Loading & Inference Strategy

### 10.1 Model Lifecycle

```mermaid
stateDiagram-v2
    [*] --> NoModel: Initial deployment
    NoModel --> Training: Admin triggers training
    Training --> Evaluating: Training complete
    Evaluating --> Active: ML beats baseline
    Evaluating --> NoModel: ML doesn't beat baseline
    Active --> Retraining: Weekly schedule / manual trigger
    Retraining --> Evaluating: New model trained
    Active --> Fallback: Model file missing / corrupt
    Fallback --> NoModel: Admin intervention
```

### 10.2 Model Storage

| Aspect | Decision |
|---|---|
| Format | joblib (scikit-learn) / XGBoost native save |
| Location | `app/ai/models/` (filesystem, gitignored) |
| Metadata | `ModelMetadata` table in DB (version, trained_at, metrics, feature_list, data_source) |
| Loading | Lazy-load on first inference request; cache in module-level variable |
| Fallback | If model unavailable, use routing-based baseline and include `model_source: "baseline"` in response |

### 10.3 Input Validation

All model inputs are validated before inference:

```python
# Example validation for ETA prediction
if not (-90 <= lat <= 90 and -180 <= lng <= 180):
    raise ValidationError("Invalid coordinates")
if remaining_distance_km < 0:
    raise ValidationError("Negative distance")
if remaining_distance_km > 200:  # Lahore is ~40km across
    raise ValidationError("Unrealistic distance for urban school transport")
```

---

## 11. Database Changes

### 11.1 New Tables Required

| Table | Purpose | Key Fields |
|---|---|---|
| `student_transport_profiles` | Store student pickup geo, preferred schedule, and school destination independently of active bookings | id, passenger_id (FK users.id), organization_id (FK), pickup_lat, pickup_lng, pickup_label, school_org_id (FK), preferred_pickup_time, preferred_days (JSON), max_monthly_fare, data_origin (`real` \| `synthetic`) |
| `optimization_results` | Store proposed and approved route optimization results | id, organization_id, status (proposed/approved/rejected/running/failed), input_params (JSON), result_data (JSON), comparison_metrics (JSON), created_by, approved_by, created_at, approved_at |
| `model_metadata` | Track ML model versions and performance | id, model_type (eta_rf/eta_xgb), version, trained_at, training_data_range, metrics (JSON: MAE, RMSE), feature_list (JSON), data_source (synthetic/real_pilot/production), is_active, file_path |
| `safety_alerts` | AI-generated safety alerts (separate from emergency_alerts) | id, trip_id, organization_id, alert_type (deviation/stale_gps/unexpected_stop/geofence/delayed_pickup), severity (high/medium/low), details (JSON: lat, lng, deviation_meters, etc.), status (open/acknowledged/resolved), created_at, resolved_at, resolved_by |
| `ai_config` | Per-organization AI feature configuration | id, organization_id, feature (clustering/optimization/eta/matching/safety), enabled (bool), config (JSON: thresholds, weights, etc.) |

### 11.2 Existing Table Modifications

| Table | Change | Reason |
|---|---|---|
| `Organization` | Add `lat`, `lng` (nullable Float), `service_areas` (JSON, nullable) | School/destination location & operator service zones for clustering/matching |
| `Route` | Add `optimization_result_id` (nullable FK), `fare_per_month` (nullable Float), `school_arrival_deadline` (nullable String `"HH:MM"`) | Link approved routes to optimization, support fare matching, and enforce school arrival constraints |
| `Trip` | Add `gps_status` (String, default "normal") | Track stale/recovered GPS status |
| `Booking` | Add `match_score` (nullable Float) | Record the AI match score when booking was created via recommendation |

> [!NOTE]
> All new columns are nullable to maintain backward compatibility. Existing data will have NULL values for new fields, and existing API responses include them as `null` or with defaults.

---

## 12. Implementation Roadmap

### Phase 1: Foundation (Week 1–2)

**Goal**: Create AI module structure, safety alerts, and rule-based matching

| Task | Effort | Dependencies |
|---|---|---|
| Create `app/ai/` package structure | 2 hours | None |
| Implement safety alert detection (rule-based) | 3 days | GPS location endpoint exists |
| Implement stale GPS monitor background job | 1 day | Safety module |
| Implement parent-to-van matching (rule-based scoring) | 2 days | Existing routes/stops/bookings |
| Add `safety_alerts` and `ai_config` tables | 0.5 day | None |
| Write tests for safety and matching | 1 day | Implementations above |
| Add AI router with safety + matching endpoints | 1 day | Implementations above |

**Deliverable**: Route deviation detection on every GPS update, stale GPS background monitor, parent van-matching recommendations

### Phase 2: Clustering & Optimization (Week 3–4)

**Goal**: Proper student clustering and OR-Tools route optimization with approval flow

| Task | Effort | Dependencies |
|---|---|---|
| Implement Haversine-aware K-Means and DBSCAN clustering | 2 days | scikit-learn, numpy |
| Implement OR-Tools CVRPTW optimization | 3 days | ortools, OSRM distance matrix |
| Add `optimization_results` table and approval workflow | 1 day | Optimization module |
| Add Organization lat/lng for destination clustering | 0.5 day | Schema migration |
| Fleet manager UI: clustering visualization + optimization comparison | 2 days | Frontend integration |
| Write tests for clustering and optimization | 1.5 days | Implementations above |

**Deliverable**: Fleet managers can cluster students, run route optimization, compare results side-by-side, and approve/reject

### Phase 3: ETA Prediction (Week 5–6)

**Goal**: ML-based ETA with proper evaluation against baseline

| Task | Effort | Dependencies |
|---|---|---|
| Build feature engineering pipeline | 2 days | Trip/GPS history data |
| Implement Random Forest training pipeline | 1.5 days | scikit-learn, joblib |
| Implement model evaluation (MAE, RMSE, comparison) | 1 day | Training pipeline |
| Add `model_metadata` table | 0.5 day | Schema migration |
| Implement ETA prediction endpoint with fallback | 1 day | Trained model |
| Integrate ETA into passenger trip tracking | 1 day | Frontend integration |
| XGBoost evaluation (optional, data-dependent) | 1 day | xgboost library |
| Write tests for ETA pipeline | 1 day | Implementation above |

**Deliverable**: ML-based ETA serving predictions with routing-based fallback, model metadata tracking, documented accuracy metrics

### Phase 4: Integration & Hardening (Week 7–8)

**Goal**: Frontend integration, security review, documentation

| Task | Effort | Dependencies |
|---|---|---|
| Fleet manager dashboard: full AI features integration | 3 days | All AI endpoints |
| Parent portal: matching + ETA integration | 2 days | Matching + ETA endpoints |
| Super admin dashboard: AI analytics and monitoring | 1.5 days | All AI endpoints |
| Security review and RBAC enforcement | 1 day | All endpoints |
| Audit logging for AI decisions | 0.5 day | ActivityLog table |
| Performance testing and optimization | 1 day | Full system |
| Documentation and API documentation | 1 day | All features |

**Deliverable**: Fully integrated AI features across all dashboards, security-hardened, documented

### Dependency Chart

```mermaid
flowchart LR
    A["Phase 1<br/>Safety + Matching<br/>(Week 1-2)"] --> B["Phase 2<br/>Clustering + Optimization<br/>(Week 3-4)"]
    B --> C["Phase 3<br/>ETA Prediction<br/>(Week 5-6)"]
    C --> D["Phase 4<br/>Integration + Hardening<br/>(Week 7-8)"]

    A -.-> C
    B -.-> D
```

> Phase 1 and Phase 2 can partially overlap since safety alerts and matching are independent of clustering/optimization.

---

## Appendix A: Technology Stack

| Component | Technology | License | Cost |
|---|---|---|---|
| Clustering | scikit-learn | BSD-3 | Free |
| Route Optimization | Google OR-Tools | Apache-2.0 | Free |
| ML Models | scikit-learn, XGBoost | BSD-3, Apache-2.0 | Free |
| Distance Matrix | OSRM (self-hosted or public) | BSD-2 | Free (self-hosted) |
| Geocoding | Nominatim (OSM) | ODbL | Free (rate-limited) |
| Geospatial | numpy, shapely (optional) | BSD | Free |
| Model serialization | joblib | BSD-3 | Free |
| Background jobs | FastAPI BackgroundTasks + asyncio | MIT | Free |
| Maps (frontend) | Leaflet + OpenStreetMap tiles | BSD-2 / ODbL | Free |

## Appendix B: Glossary

| Term | Definition |
|---|---|
| CVRPTW | Capacitated Vehicle Routing Problem with Time Windows |
| DBSCAN | Density-Based Spatial Clustering of Applications with Noise |
| ETA | Estimated Time of Arrival |
| MAE | Mean Absolute Error |
| RMSE | Root Mean Square Error |
| OSRM | Open Source Routing Machine |
| OR-Tools | Google Operations Research Tools |
| VRP | Vehicle Routing Problem |
