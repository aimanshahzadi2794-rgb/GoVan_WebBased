# Prioritized Implementation Roadmap

Effort is a planning estimate for a small team; refine with the supervisor. Keep current enterprise components and APIs where compatible rather than rebuilding them.

## Phase 0 — Baseline and pilot governance (P0)

| Task | IDs | Approach and dependency | Acceptance | Estimate |
|---|---|---|---|---|
| Approve MVP/open decisions | All; OD-01–16 | Decide provider scope, recurring period, fare/cancellation, guardian verification, retention, maps, SOS response and enterprise permissions. Record decisions. | Approved baseline/change record with owner/date for each decision. | 2–4 days, low |
| Child privacy/safety design | FR-021–024,073,100–104; NFR-006,013,014 | Define consent, guardian evidence, location retention/access cutoff, incident escalation and recovery before real child data. | Institution-approved flow; negative access tests; SOS/restore tabletop. | 1–2 weeks, medium |
| Production configuration preflight | FR-001, NFR-005,015 | Verify HTTPS, separate environments, CORS/origins, `GOVAN_SECRET_KEY`, bootstrap-token operation/rotation without logging values. | Production mode rejects insecure/missing settings; no credentials in repo/build logs. | 2–4 days, low |

## Phase 1 — Marketplace and recurring transport (P0)

| Task | IDs | Approach and dependency | Acceptance | Estimate |
|---|---|---|---|---|
| Provider/driver identity and memberships | FR-012,013,051–058; NFR-007,010,012 | Additive schema for verified independent driver profile, owner/client vehicle assignment and accepted organization memberships with action/resource scope, dates and revocation. Preserve one User identity/default deny. Depends on approved role/verification policy. | Independent registration and invitation acceptance; context switching; revocation, tenant isolation and overlap tests; no duplicate identities. | 2–3 weeks, high |
| Service listing/schedule inventory | FR-030–036,054–059,130,133 | API for approved provider listings, coverage/stops, schedule/effective dates, safe capacity, seat availability and configurable fare basis. Depends on provider model and map/fare decision. | Only active verified listings appear; capacity is atomic; fare units/period and estimate are visible. | 2–3 weeks, high |
| Recurring arrangement lifecycle | FR-040–048; NFR-003,007 | Model guardian/child/service/period, states, cancellation cutoff, capacity reservations and dated-run manifest generation. Preserve old Booking contracts. | One confirmation covers recurring period; no daily request; concurrent approvals cannot overbook; generated manifests are idempotent and tenant-scoped. | 3–4 weeks, high |
| Search-first Parent PWA | FR-020–036,040,045,130,133; NFR-008,009 | Location/manual pickup, destination, schedule, inclusive comparable-fare range, availability, verified provider details and recurring request. Depends on APIs and guardian policy. | Parent acceptance path with loading/empty/error states and responsive/accessibility review. | 2–3 weeks, high |

## Phase 2 — Operational/mobile completion (P1)

| Task | IDs | Approach and dependency | Acceptance | Estimate |
|---|---|---|---|---|
| Connect Flutter transport | FR-001–004,021,040,070–082,090–104; NFR-002,004,009 | Replace mock repository by API repositories after contracts stabilize; preserve secure sessions/offline/error behavior. | Parent/guardian/driver acceptance on compact and standard devices; server enforces role/resource scopes. | 3–4 weeks, high |
| Per-passenger attendance | FR-080–083; NFR-012 | Add boarding/drop-off event against assigned trip manifest with actor/time/audit and scoped notification. | Non-manifest passenger denied; events persist and only authorized guardian receives update. | 1–2 weeks, medium |
| Notifications and SOS operations | FR-048,082,090–104; NFR-004,012 | Retain in-app events; select push/email channel, delivery state/retry and named human escalation. | Correct recipients, durable events, provider-failure handling, acknowledgment and response rehearsal. | 2–3 weeks, high |
| Provider/admin UI | FR-010–014,046,050–064,074,102,110–113 | Extend existing dashboard for listing, verification, membership and incident workflows. | Scoped views, audit trail, filters and responsive review pass. | 2–3 weeks, high |

## Phase 3 — Evidence and demonstration (P1/P2)

| Task | IDs | Approach and dependency | Acceptance | Estimate |
|---|---|---|---|---|
| Constrained route optimization | AI-001–003, FR-060–064 | Keep demo clearly labeled; add reproducible optimizer only with justified dependency, routing graph and explicit constraints. | Same-input baseline comparison; capacity/pickup-drop/time constraints enforced; synthetic data disclosed. | 2–3 weeks, high |
| ETA and matching evidence | AI-004–005, FR-033–035,059,076,113 | Start with transparent distance/rules; collect consented observations and evaluate before claiming prediction. | Named sample/split, ETA MAE, explainable eligible-only ranking and fare basis. | 2–4 weeks, high |
| Deviation/support/analytics | AI-006, FR-103,110–113,131–132 | Add uncertain threshold alerts with human review, complaints and defined metrics. | False-positive review, resolution workflow, sample sizes and audit. | 2–3 weeks, medium/high |
| Full regression and pilot rehearsal | Approved MVP FR/NFR/AI | Contract, tenant, migration, browser, device, security and restore checks on disposable/pilot-safe data. | Every Must acceptance marked Verified with evidence; no real child data in demo fixtures. | 1–2 weeks, high |

Sequence: Phase 0 governance before schema changes; Phase 1 data contracts before clients; Phase 2 delivers connected journeys; Phase 3 creates reproducible evaluation and pilot evidence. Do not claim “80%” by counting screens or unverified code. Recalculate only using accepted denominators and verified criteria.
