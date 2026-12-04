# MVP and Live Demo Readiness

## Assessment

**Not ready to demonstrate the revised SRS MVP end-to-end.** A constrained organization operations demo can show Super Admin onboarding/review, manager administration, dated route/vehicle/trip operations, some booking decisions, tracking and alerts on synthetic data. The revised MVP also needs verified marketplace supply, independent drivers/memberships, parent discovery and recurring provider-approved arrangements generating run manifests. Those connected paths do not exist.

Prior runtime notes (not rerun) report backend health/login smoke, portal/PWA startup, a synthetic public organization application and pending member request. SMTP was disabled. These are smoke checks, not complete requirement demonstrations.

| Role | Existing working steps | Missing / blockers | Demo dependency |
|---|---|---|---|
| Super Admin | Bootstrap with configured token → login → inspect verified application → approve/reject → provision manager | Provider listing moderation, incident/support completeness | Disposable application; controlled test-email outbox. Never show bootstrap value. |
| Organization/Fleet Manager | Activate account → users/vehicles/routes → dated trip → dated booking decision → reports/alerts | Published service inventory, recurring seats and full conflict checks | Seeded synthetic org/vehicle/routes; disclose demo rows. |
| Enterprise driver | PWA assigned trip → start/end → browser GPS → stop event | Accepted membership/revocation, passenger attendance and Flutter sync | Browser geolocation permission and suitable HTTPS/localhost. |
| Independent driver | No complete path | Registration, verification, vehicle/listing/coverage/fare, inquiry and context switching | Requires new approved workflows. |
| Parent/Guardian | Login → linked child → legacy dated booking/tracking/notifications/SOS | Search/provider comparison and recurring approval without daily request | Synthetic linked child/trip; no live child data. |
| Student/Passenger | PWA login/dated booking/tracking; local Flutter demo | Manifest attendance and revised recurring-service authorization | Synthetic account only. |

## Minimum honest interim demo

1. Disclose organization-first, date-based legacy booking and seeded synthetic data; do not label it a completed SRS 2.2 marketplace.
2. Show verified-email application, Super Admin review and Fleet Manager activation with controlled test email/token handling. Do not claim SMTP delivery.
3. Demonstrate manager vehicle/route/trip operations and dated booking decision on disposable accounts/data.
4. Show PWA GPS/tracking only if the real demo environment supports browser geolocation and scoped synthetic accounts; display timestamp and ETA limitations.
5. Label algorithm panels heuristic/simulated, identify input data, and do not claim real traffic or validated accuracy.
6. Label Flutter transport surfaces as local prototype unless a connected workflow has separately been verified.

## Physical/external validation still needed

Android/iOS permissions, secure session restore and background GPS; network-loss retry; deployed HTTPS/API origins/CORS/deep links; real SMTP; push/SMS and SOS responders; guardian consent; routing-service licensing/coverage and ETA error; and the complete parent→recurring arrangement→run-manifest flow.

Onboarding is substantially demonstrable with controlled test email; enterprise operations are partially demonstrable; legacy parent route/date booking is demonstrable but conflicts with revised direction; independent marketplace and recurring MVP are not demonstrable; Flutter safety/trip workflows are mock-only.
