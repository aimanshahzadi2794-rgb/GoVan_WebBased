# AI and Intelligent Features Audit

| Requirement | Current implementation evidence | Classification | Demo readiness / gap |
|---|---|---|---|
| AI-001 K-Means/DBSCAN pickup grouping | `backend/app/routers/demo.py::cluster` has deterministic K-means over pickup coordinates in the named synthetic/demo organization; Admin Demo Control Center displays assignments. No DBSCAN found. | MOCK | Can show sample output, not validated pilot clustering or quality baseline. |
| AI-002 route/stop optimization | `demo.py::compare` uses nearest-neighbor ordering with last stop fixed; `routing.py` uses OSRM-compatible metrics or Haversine fallback. No OR-Tools integration found. | MOCK | Heuristic demo only; disclose baseline, routing source and limitations. It is not constrained VRP optimization. |
| AI-003 preserve capacity/pickup-drop/time windows | Demo comparison emits simple capacity violations; scheduler checks selected route time intervals and weekday overlap for shared driver/vehicle. | MOCK | Does not prove all capacity, pickup/drop and time-window constraints for an optimizer. |
| AI-004 ETA from distance/speed/history/current location | Demo ETA uses latest GPS coordinate, nearest stop, route metrics and user-selected traffic multiplier. No speed/history calibration. | MOCK | Synthetic route-based estimate only; no dataset split, MAE or validated traffic claim. |
| AI-005 service ranking | No provider listings/discovery ranker or matching API found. | MISSING | Requires verified listings, location/destination, schedule, comparable fare and availability data. |
| AI-006 route deviation/unusual stop | No production detector or evidence-based threshold alert found. SOS and synthetic traffic alerts are not deviation detection. | MISSING | Requires route corridor, GPS quality thresholds, false-positive evaluation and human review. |

No evidence of ML training data, model versioning, reproducible experiments, real Lahore traffic, evaluation sample, precision/recall or ETA MAE was found. Synthetic records are appropriate for classroom illustration if disclosed, not market-validated prediction. Distance/fare recommendation (FR-059) is separately missing: a distance utility is not a fare feature without configurable rates, currency, comparable fare basis and API/UI integration.

Recommended sequence after the marketplace model exists: baseline distance/rule matching → collect consented pilot observations → define evaluation split/metric → implement reproducible route constraints → compare against named baseline → add ETA/deviation prediction only after data and response ownership are established.
