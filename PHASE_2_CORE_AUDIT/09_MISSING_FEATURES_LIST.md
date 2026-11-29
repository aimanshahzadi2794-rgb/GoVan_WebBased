# Prioritized Missing Features and Gaps

## P0 — Needed for a credible core product

1. **Public organization application and approval:** website CTA currently opens admin-only organization CRUD. Need application intake, verification/approval statuses, approved organization setup, and controlled organization-admin provisioning.
2. **Real Flutter transport integration:** replace in-memory repository flows with APIs for passenger booking, guardian-child data, driver assignments, trip lifecycle, attendance, notifications, and SOS; make persisted state authoritative.
3. **End-to-end verification environment:** a staging configuration with API URL, CORS, admin website URL, and mobile build-time URL; execute registration → booking → approval → assignment → trip tracking → notification from deployed clients.

## P1 — Reliability and user access

4. **Password-reset delivery:** email/SMS provider, safe reset-link generation, delivery and expiry UX. Backend token storage exists but no delivery exists.
5. **Browser session hardening:** reduce XSS token exposure, validate current identity on app startup, and handle 401/session expiry consistently.
6. **Operational notifications:** add push/web-push delivery and delivery/retry state for trip updates, delays, and SOS; current DB in-app notifications require app polling.
7. **Driver location reliability:** background-capable mobile location collection, queued upload/acknowledgement semantics, freshness indicators, and reconnection tests. Current PWA uses foreground browser geolocation; Flutter screens are mocked.
8. **Vehicle maintenance route contract:** reconcile admin UI `/vehicles/{id}/maintenance` calls with backend `/maintenance/` endpoint shape.
9. **Production routing configuration:** configure a supported OSRM-compatible routing service; otherwise current Haversine estimate is a straight-line fallback. Define real traffic/ETA data before claiming prediction.

## P2 — Expanded operations and governance

10. **Safety escalation:** real contact/escalation channel, acknowledgements, dispatch workflow, and audit trail around SOS; current Flutter SOS is local memory.
11. **Optimization/prediction:** implement and measure real schedule/route optimization or prediction. Existing demo clustering/scheduling and traffic multipliers are demonstrations/heuristics.
12. **Account security:** MFA for administrators, credential/session revocation, and a defined account recovery process.
13. **Remove or isolate legacy Flutter local auth:** old `GetStorage` controller stores local user/password data and is not the current auth integration.
14. **Public website contact integration:** static form uses mailto/placeholder contact details and has no backend inquiry submission.
15. **Production direct-route/deep-link verification:** ensure SPA rewrite behavior and configured site/admin URLs across desktop and mobile deployments.

## Existing features to preserve

Backend auth, tenant scoping, vehicle/route/trip/booking APIs, guardian links, in-app notifications, alerts, reports, audit logs, and Alembic migrations already exist. Improvements should extend those contracts rather than create parallel APIs or duplicate forms.
