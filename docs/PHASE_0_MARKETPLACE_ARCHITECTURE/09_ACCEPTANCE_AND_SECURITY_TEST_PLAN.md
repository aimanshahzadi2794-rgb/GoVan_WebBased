# Acceptance and Security Test Plan

This is a proposed test plan; no tests were run in Phase 0. The prior stabilization report records 120 backend and 15 Flutter tests passing. The source baseline is now verified as govan-development at 801c40d, matching origin/govan-development.

## Phase 1.1 independent driver identity

| Scenario | Type | Expected result / evidence |
|---|---|---|
| New email registers with no organization | Positive API | One User(driver), one DriverProfile and one independent Provider in email_pending state; 202 generic response; no JWT. |
| Payload requests super_admin/admin/org/provider_id or verified status | Negative schema/API | Rejected/ignored only under explicit safe contract; never elevate/attach. Test database has no privileged/user-org side effect. |
| Duplicate exact and case-variant email | Negative + concurrency | No second User/profile/provider. Existing identity unchanged. Race yields one identity; case-insensitive index/transaction resolves it. |
| Existing org-bound driver repeats independent signup | Negative compatibility | No duplicate or implicit independent-provider conversion; original organization_id and login remain unchanged. |
| Valid email token | Positive | Token hash resolves once; profile moves to profile_incomplete; timestamp set; token marked used. |
| Expired, random, replayed, revoked token | Negative | Generic 400/410; no state mutation and no sensitive token echo. |
| Resend | Positive/negative | Cooldown and sibling-token revocation; same public response for eligible and ineligible/unknown email; delivery status never falsely claims SMTP. |
| Profile/document ownership | Positive/negative | Owner can submit approved metadata; another driver gets 404/403; wrong file type/size/content is rejected; no storage key/bytes in ordinary response. |
| Super Admin review | Positive | Super Admin can inspect redacted queue and approve/reject with reason/time; events audited. |
| Legacy admin and tenant roles attempt review | Negative | 403; cannot access documents or modify provider state. |
| Email verified, provider unverified attempts listing/assignment | Negative | Denied. Email confirmation is not provider/driver approval. |
| Existing workflows | Regression | Current org member signup/approval, application verify/resend/status, verified-email approval, Fleet Manager provision/activation, bootstrap and login contracts remain unchanged. |

Required existing test areas to preserve: backend/tests/test_auth.py, test_tenant_access.py, test_organization_applications.py, test_application_verification_and_provisioning.py, test_password_reset.py. New focused file proposed: test_driver_onboarding.py. Use captured email outbox, fake private document storage adapter and synthetic identities; never contact real addresses in CI.

## Phase 1.2 membership and authorization

- Invitee accepts only own unexpired invitation; cannot accept another driver's ID/token.
- Unaccepted, expired, suspended, revoked or out-of-effective-range membership cannot authorize any enterprise action.
- A driver with N memberships sees only accepted contexts; changing UI/header context does not expand API access.
- Manager of org A cannot read/write org B membership/resource; manager cannot grant permissions outside own template.
- Membership permission absent, wrong resource/action, resource-specific mismatch, expired grant all deny by default.
- Revocation races with action: transaction/order guarantees no request after committed revocation is authorized; no stale cache allows continued access.
- Legacy User.organization_id continues old scoped endpoints; it never auto-grants new membership access.
- Independent personal listing/trip/passenger/earnings are inaccessible from enterprise contexts unless expressly shared for one assigned task.

## Assignment conflict tests

- Create overlapping driver assignments in independent and enterprise contexts; second transaction returns 409.
- Create overlapping vehicle assignment/trips; second returns 409.
- Boundary non-overlap at exact end/start follows approved interval convention.
- Concurrent two-worker Postgres tests and SQLite tests use same resource lock service and preserve invariant.
- Membership revoke or vehicle unassign while scheduled work exists follows approved policy and does not delete history.

## Phase 1.3–2.2 marketplace and recurring capacity tests

- Only verified/active providers, drivers, vehicles/listings enter discovery; paused/closed/unverified unavailable.
- Search filters validate min <= max, currency and fare basis; exact boundaries inclusive; generalized coverage returned, no home coordinate/private plate/document.
- Fare recommendation states route-distance source, rate version, currency, amount and per journey/per service-period basis; provider final fare can differ; no gateway fields/credentials.
- Parent request requires currently verified GuardianLink to the passenger; guessed passenger/listing/stop IDs do not grant access.
- Arrangement transitions: pending can confirm/reject/cancel; confirmed can cancel/complete/expire according to policy; invalid repeat transitions are rejected/idempotent only where specified.
- Approval reserves all eligible service-date slots atomically; concurrent final-seat requests allow no more than available capacity.
- Legacy dated Booking and recurring Arrangement against the same route/run share one allocator; capacity counts are reconciled before public listing activation.
- Cancellation releases only future capacity permitted by policy; historical reservations and attendance remain.
- Manifests generate deterministically/idempotently from active arrangements; unrelated passengers not present; driver can view only assigned trip.
- Attendance requires a manifest entry and assigned actor; duplicate event requests are idempotent or conflict per contract; timestamps/actor retained.

## Authorization/privacy test matrix

| Principal | Try | Expected denial boundary |
|---|---|---|
| Legacy admin | Approve provider, change membership, view Super Admin queue | 403; existing strict policy preserved. |
| Organization manager A | List providers' private docs, read organization B, alter personal driver profile, manage unrelated trips | Denied/404; only scoped grants work. |
| Enterprise driver | Read another org assignment, own unrelated independent customer/earnings, another driver profile/document | Denied; own explicitly shared assigned run only. |
| Independent driver | Change organization_id, grant self membership, read unowned vehicle/passenger | Denied. |
| Guardian | Guess passenger ID, use revoked GuardianLink, view location after active run authorization ends | Denied; only verified linked child/authorized active run. |
| Student/passenger | Read another passenger/guardian or edit manifest/attendance | Denied. |
| Public user | Enumerate account email/provider docs or access precise home coordinates | Generic registration responses; private data absent. |
| Super Admin | View sensitive docs/incident data | Least-privilege, explicit purpose, audited access; no general impersonation. |

## Migration/data-preservation checks

- Before migration, capture disposable consistent backup, revision and counts; never use original DB for tests.
- Check one Alembic head and each new revision descends from current head. Upgrade clean DB and disposable copy at f3a7c9d2e610.
- Compare unchanged row counts/keys for users, organizations, organization applications/workflows/tokens, organization member requests, vehicles, routes/stops, trips/locations, bookings, guardian links, alerts, notifications and activity logs.
- Assert existing user roles/organization_id/password hashes remain unchanged and no account is promoted/merged.
- Scan case-folded duplicate User emails before the unique lower(email) index. If any collision exists, fail migration without rewriting accounts.
- Verify FK/check/index behavior on both SQLite and PostgreSQL; verify downgrade does not become the only recovery path after marketplace writes.
- Test new schema against SQLAlchemy model metadata and inspect actual Alembic head/table constraints.

## Manual/runtime acceptance

After approved implementation: verify browser/Flutter onboarding screens, accessible error/loading states, secure document upload access, email verification links on configured hosts, protected Super Admin review, expiry/revocation, compact mobile layout and Android/iOS token/storage behavior. Test geolocation, live location and SOS only after separate phases and institutional consent. SMTP delivery requires an explicitly configured test provider and a controlled recipient; do not claim delivery from mocked outbox tests.

## Gate and pass criteria

No rollout if any cross-tenant/private-document test fails, if a legacy auth/onboarding regression occurs, if multiple Alembic heads exist, if an email collision causes data loss, if shared booking capacity can overbook, or if a child location is exposed without active verified guardian authorization. Record each SRS ID, test name, environment, result and reproducible evidence before counting it Verified.
