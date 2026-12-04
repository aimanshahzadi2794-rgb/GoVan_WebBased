# SRS v2.2 Requirements Traceability Audit

Source: complete `GoVan_SRS_v2.2_Revised.docx` (79 FR, 15 NFR, 6 AI; 100 requirements). Audit baseline: `govan-development` at `801c40d99484b451f3c25e4aa0f77178980d5d9e`. The CSV is the machine-readable register. Wording and priorities are retained from the SRS. Batch 5A reassessment checkpoint: e784f74cf2bec63b54daa871bed225a739c03f61. Updated entries use Batch 1–4 validation. Unchanged entries retain the original audit evidence.

Current Batch 5B status counts: COMPLETE: 29, PARTIAL: 62, MISSING: 4, FUTURE SCOPE: 2, NOT VERIFIED: 3.

Batch 5B changes are recorded only on affected lines below.

## FR-001 — Must

**Requirement:** The system shall allow authorized users to log in using the existing FastAPI authentication mechanism.

- **Role:** All users; Super Admin bootstrap
- **Backend/API:** backend/app/routers/auth.py; backend/app/auth.py; backend/app/deps.py
- **Frontend:** admin-web/src/api.js; govan-app/src/api.js; GoVan-main/lib/features/shared/api_auth.dart
- **Data:** backend/app/models.py (User, PasswordResetToken)
- **Tests:** backend/tests/test_auth.py; test_password_reset.py; test_tenant_access.py
- **Runtime:** Prior synthetic login smoke; all-role/device acceptance not rerun
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## FR-002 — Must

**Requirement:** The system shall route users to interfaces permitted by their assigned role(s).

- **Role:** All users; Super Admin bootstrap
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Existing role navigation now reaches independent workflows. Enterprise context switching remains open.

## FR-003 — Must

**Requirement:** The system shall enforce role and organization/provider authorization on every protected API request.

- **Role:** All users; Super Admin bootstrap
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Ownership and scoped arrangement, attendance and trip checks are exercised. Assignment permissions and a comprehensive protected-route audit remain open.

## FR-004 — Must

**Requirement:** The system shall support account activation/deactivation and secure password handling.

- **Role:** All users; Super Admin bootstrap
- **Backend/API:** backend/app/routers/auth.py; backend/app/auth.py; backend/app/deps.py
- **Frontend:** admin-web/src/api.js; govan-app/src/api.js; GoVan-main/lib/features/shared/api_auth.dart
- **Data:** backend/app/models.py (User, PasswordResetToken)
- **Tests:** backend/tests/test_auth.py; test_password_reset.py; test_tenant_access.py
- **Runtime:** Prior synthetic login smoke; all-role/device acceptance not rerun
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## FR-005 — Should

**Requirement:** The system should support secure password reset and recovery.

- **Role:** All users; Super Admin bootstrap
- **Backend/API:** backend/app/routers/auth.py; backend/app/auth.py; backend/app/deps.py
- **Frontend:** admin-web/src/api.js; govan-app/src/api.js; GoVan-main/lib/features/shared/api_auth.dart
- **Data:** backend/app/models.py (User, PasswordResetToken)
- **Tests:** backend/tests/test_auth.py; test_password_reset.py; test_tenant_access.py
- **Runtime:** Prior synthetic login smoke; all-role/device acceptance not rerun
- **Status:** **PARTIAL** — Hashed, expiring, single-use reset record exists; no configured user delivery path was verified.

## FR-010 — Must

**Requirement:** Super Admin shall create, review, approve, reject, suspend and reactivate school and provider records.

- **Role:** Applicant/Super Admin/Fleet Manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Super Admin reviews and decides independent driver submissions. Full suspension and reactivation lifecycle is not evidenced.

## FR-011 — Must

**Requirement:** An organization/provider shall maintain name, type, address/service area, contact details and status.

- **Role:** Applicant/Super Admin/Fleet Manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Organizations and independent profiles/listings store relevant fields. Unified provider record and full maintenance lifecycle are incomplete.

## FR-012 — Must

**Requirement:** The system shall distinguish school/institution organizations from independent transport providers.

- **Role:** Applicant/Super Admin/Fleet Manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — School institutions remain organization types while listings have mutually exclusive independent-driver or organization ownership. Both provider paths are exercised by marketplace tests.

## FR-013 — Should

**Requirement:** The system shall represent internal fleet ownership separately from external provider ownership and client assignment.

- **Role:** Applicant/Super Admin/Fleet Manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Independent vehicles carry a separate owner selector. Enterprise/client assignment remains incomplete.

## FR-014 — Must

**Requirement:** The system shall record provider verification status, reviewer and decision timestamp.

- **Role:** Applicant/Super Admin/Fleet Manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Independent driver review persists verification state, reviewer and timestamp. Existing organization application review remains in place.

## FR-020 — Must

**Requirement:** A guardian shall manage their own profile/contact information.

- **Role:** Guardian/Passenger/Organization Admin
- **Backend/API:** backend/app/routers/guardian.py; users.py; models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/GuardianDashboard.jsx; GoVan-main/lib/features/shared/role_home_screen.dart
- **Data:** User, GuardianLink, StudentTransportProfile
- **Tests:** backend/tests/test_guardians.py; test_tenant_access.py
- **Runtime:** Limited synthetic access smoke; no child pilot
- **Status:** **MISSING** — No guardian-owned profile/contact management workflow was found.

## FR-021 — Must

**Requirement:** A guardian shall view one or more linked child/passenger profiles.

- **Role:** Guardian/Passenger/Organization Admin
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Guardian PWA and Flutter show API-backed linked child profiles. Guardian scope and linked child visibility have focused test evidence.

## FR-022 — Must

**Requirement:** An authorized organization/provider admin shall create or verify a passenger record and associate it with the service/school.

- **Role:** Guardian/Passenger/Organization Admin
- **Backend/API:** backend/app/routers/guardian.py; users.py; models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/GuardianDashboard.jsx; GoVan-main/lib/features/shared/role_home_screen.dart
- **Data:** User, GuardianLink, StudentTransportProfile
- **Tests:** backend/tests/test_guardians.py; test_tenant_access.py
- **Runtime:** Limited synthetic access smoke; no child pilot
- **Status:** **PARTIAL** — Some related code exists; full SRS acceptance and/or end-to-end evidence is incomplete.

## FR-023 — Must

**Requirement:** The system shall record guardian authorization/relationship verification appropriate to the pilot.

- **Role:** Guardian/Passenger/Organization Admin
- **Backend/API:** backend/app/routers/guardian.py; users.py; models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/GuardianDashboard.jsx; GoVan-main/lib/features/shared/role_home_screen.dart
- **Data:** User, GuardianLink, StudentTransportProfile
- **Tests:** backend/tests/test_guardians.py; test_tenant_access.py
- **Runtime:** Limited synthetic access smoke; no child pilot
- **Status:** **PARTIAL** — Guardian link is persisted and access-checked; explicit verification/consent lifecycle is incomplete.

## FR-024 — Must

**Requirement:** The system shall support correction/revocation of an incorrect guardian link.

- **Role:** Guardian/Passenger/Organization Admin
- **Backend/API:** backend/app/routers/guardian.py; users.py; models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/GuardianDashboard.jsx; GoVan-main/lib/features/shared/role_home_screen.dart
- **Data:** User, GuardianLink, StudentTransportProfile
- **Tests:** backend/tests/test_guardians.py; test_tenant_access.py
- **Runtime:** Limited synthetic access smoke; no child pilot
- **Status:** **PARTIAL** — Admin link management exists; fully auditable correction/revocation workflow is not demonstrated.

## FR-030 — Must

**Requirement:** An approved provider shall publish a school-transport service listing.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Verified independent drivers and approved organizations can publish active listings with owned vehicles. Marketplace tests exercise both paths and reject unverified publication.

## FR-031 — Must

**Requirement:** A provider shall define route stops or pickup areas served by a listing.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Listing creation records pickup coverage and destination. Discovery filters those fields and the synthetic workflow exercises the listing.

## FR-032 — Must

**Requirement:** A provider shall publish service capacity and available seats for a defined schedule/service period.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Listings publish schedule and remaining seats with reserve/release behavior. No agreed end date or fully timetable-aware inventory.

## FR-033 — Must

**Requirement:** Parent home search shall support current or manually entered location, pickup, destination/school, minimum and maximum preferred fare, schedule and availability.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Parent PWA search now exposes the existing service-day parameter alongside availability and fare. Flutter/PWA search APIs and synthetic discovery test.
- **Status:** **PARTIAL** — Parent PWA search now exposes the existing service-day parameter alongside availability and fare. Flutter/PWA search APIs and synthetic discovery test. Current-location matching and consistent mobile schedule filters remain open.

## FR-034 — Must

**Requirement:** A parent shall view service details before requesting a booking.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Search cards show provider, vehicle, schedule, fare and availability before opening the recurring request form. Discovery response is tested with synthetic listings.

## FR-035 — Must

**Requirement:** Estimated pickup times and availability shall be labelled as estimates where not guaranteed.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. PWA labels listing seats as unreserved until acceptance and live arrival as an estimate. Parent PWA build.
- **Status:** **PARTIAL** — PWA labels listing seats as unreserved until acceptance and live arrival as an estimate. Parent PWA build. Equivalent availability language across mobile screens remains incomplete.

## FR-036 — Must

**Requirement:** A provider shall pause, edit or close a listing.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Scoped listing PATCH and active/inactive publication controls are connected in Admin Web, PWA and Flutter. Focused transport test proves owner edit, outsider denial and rejection of fare edits with an accepted reservation.
- **Status:** **COMPLETE** — Scoped listing PATCH and active/inactive publication controls are connected in Admin Web, PWA and Flutter. Focused transport test proves owner edit, outsider denial and rejection of fare edits with an accepted reservation. Inactive listings close discovery and new intake without deleting existing arrangements.

## FR-040 — Must

**Requirement:** A parent shall request recurring transport for a verified linked child, specifying service, pickup/drop, start date and agreed service period; daily booking is not required.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Authorized linked-child requests work without daily booking and include start date and pickup/drop fields. An agreed end/service period and formal verification acceptance remain incomplete.

## FR-041 — Must

**Requirement:** Provider manager shall approve or reject a pending request.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Provider owner or scoped manager can accept or reject pending arrangements through the decision API and portal controls; provider ownership denial and acceptance have API coverage.

## FR-042 — Must

**Requirement:** The system shall maintain booking states Pending, Approved/Confirmed, Rejected, Cancelled and Completed as applicable.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Recurring states include pending, accepted, rejected and cancelled. Recurring completion/service-period closure is absent.

## FR-043 — Must

**Requirement:** The system shall prevent confirmed bookings exceeding capacity for the relevant service recurring service period and scheduled runs.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — SQLite serializes acceptance and shares capacity with dated booking approvals. Capacity conservatively assumes same-vehicle overlap rather than the whole schedule/service period.

## FR-044 — Must

**Requirement:** Reservations shall cover the agreed recurring service period; dated operational runs inherit eligible passengers from active arrangements.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Trip manifests inherit eligible recurring riders when a single vehicle run and ordered named stops match. No explicit run assignment or agreed end date.

## FR-045 — Must

**Requirement:** A parent shall cancel a booking subject to the published policy and cutoff.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Parent cancellation releases a reservation. Published cutoff/policy enforcement is missing.

## FR-046 — Must

**Requirement:** A provider shall view transport arrangement requests and confirmed manifests for its services.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Fleet Trips now loads the authorized passenger manifest and attendance via its existing API. Admin Web build and prior manifest authorization tests.
- **Status:** **PARTIAL** — Fleet Trips now loads the authorized passenger manifest and attendance via its existing API. Admin Web build and prior manifest authorization tests. Explicit recurring assignment and ambiguous runs still require reconciliation.

## FR-047 — Could

**Requirement:** The system could support a waitlist for full services.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/bookings.py; trips.py; models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/PassengerDashboard.jsx; GoVan-main/lib/features/shared/role_home_screen.dart
- **Data:** Booking, Route, Trip; no recurring arrangement model
- **Tests:** backend/tests/test_booking_lifecycle.py; test_alerts_and_bookings.py
- **Runtime:** Member/onboarding smoke only; no recurring flow smoke
- **Status:** **MISSING** — No meaningful implementation was found.

## FR-048 — Must

**Requirement:** The system shall notify parent and provider when booking status changes.

- **Role:** Parent/Guardian/provider manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Recurring submit, accept, reject and cancel events notify guardian and scoped provider atomically. Legacy request/decision handlers also notify scoped managers. Focused lifecycle tests cover accepted and cancelled delivery.
- **Status:** **PARTIAL** — Recurring submit, accept, reject and cancel events notify guardian and scoped provider atomically. Legacy request/decision handlers also notify scoped managers. Focused lifecycle tests cover accepted and cancelled delivery. Legacy completed bookings still use trip-end delivery rather than a separate booking-completed event for both parties.

## FR-050 — Must

**Requirement:** An authorized manager shall create/update vehicles with registration, make/model, capacity and status.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/drivers.py; vehicles.py; routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx; Flutter role home
- **Data:** User, Vehicle, Route; no driver membership/listing entities
- **Tests:** backend/tests/test_vehicles.py; test_users.py; test_tenant_access.py
- **Runtime:** No independent-driver runtime flow
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## FR-051 — Must

**Requirement:** Drivers shall self-register or accept an enterprise invitation using one personal identity; managers may provision or invite only within their authorized organization.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Independent registration and enterprise invitations use one account. Email gating, invitation acceptance and cross-tenant denial are covered by marketplace tests.

## FR-052 — Must

**Requirement:** An authorized manager shall assign driver and vehicle to service/trip subject to availability checks.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/drivers.py; vehicles.py; routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx; Flutter role home
- **Data:** User, Vehicle, Route; no driver membership/listing entities
- **Tests:** backend/tests/test_vehicles.py; test_users.py; test_tenant_access.py
- **Runtime:** No independent-driver runtime flow
- **Status:** **PARTIAL** — Trip assignment exists; temporal collision and independent/enterprise rules are incomplete.

## FR-053 — Should

**Requirement:** The system should retain vehicle ownership separately from client assignment when external fleets are used.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Independent ownership is separate from organization association. Explicit authorized external fleet assignments are absent.

## FR-054 — Must

**Requirement:** Published service capacity shall never exceed verified safe/legal vehicle seating capacity.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Draft seats are bounded by vehicle capacity and discovery clamps available inventory. Secure evidence for verified legal capacity is absent.

## FR-055 — Must

**Requirement:** Independent drivers shall maintain their own profile, licence/vehicle verification, service areas, origin/destination coverage, organizations served, availability, capacity and fares. Acceptance: Only verified active listings appear in discovery.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Independent profile, review, vehicle, coverage, fares and verified-only discovery work. Secure evidence and full availability/organization maintenance are incomplete.

## FR-056 — Must

**Requirement:** The system shall support independent, enterprise-affiliated and enterprise-managed working relationships using explicit accepted memberships. Acceptance: One driver can switch contexts without creating duplicate accounts.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Explicit invitations and accepted/revoked memberships exist. No authorized context switching or complete managed assignment flow.

## FR-057 — Must

**Requirement:** Enterprise permissions shall be scoped to membership, resource, action and effective period; default access is denied. Acceptance: Enterprise cannot access unrelated personal trips, earnings or customers; revocation blocks future access.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Membership records are scoped and separate from personal data. Stored permission flags do not authorize enterprise resources, actions or effective periods.

## FR-058 — Must

**Requirement:** The system shall prevent overlapping independent and enterprise assignments for the same driver or vehicle. Acceptance: Concurrent conflicting assignments are rejected server-side.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/drivers.py; vehicles.py; routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx; Flutter role home
- **Data:** User, Vehicle, Route; no driver membership/listing entities
- **Tests:** backend/tests/test_vehicles.py; test_users.py; test_tenant_access.py
- **Runtime:** No independent-driver runtime flow
- **Status:** **PARTIAL** — Demo scheduler checks selected overlaps; authoritative server-side independent/enterprise collision prevention absent.

## FR-059 — Must

**Requirement:** The system shall recommend a fare using route distance in kilometres and configurable base/per-km rates. Acceptance: Show distance, rate, fare basis and estimate; driver may set the final offered fare. No validated market rate is assumed.

- **Role:** Driver/Fleet Manager/Organization Admin
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Advisory distance-based fare uses a configurable per-km rate and exposes its formula through the API. Separate base fare and consistent in-app breakdown are absent.

## FR-060 — Must

**Requirement:** An authorized manager shall create/update routes with ordered stops and geographic coordinates.

- **Role:** Manager/Driver
- **Backend/API:** backend/app/routers/routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx
- **Data:** Route, Stop, Trip
- **Tests:** backend/tests/test_routing.py; test_route_updates.py
- **Runtime:** Portal startup only; no full acceptance demo
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## FR-061 — Must

**Requirement:** An authorized manager shall define operating days, pickup/drop windows and schedule details.

- **Role:** Manager/Driver
- **Backend/API:** backend/app/routers/routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx
- **Data:** Route, Stop, Trip
- **Tests:** backend/tests/test_routing.py; test_route_updates.py
- **Runtime:** Portal startup only; no full acceptance demo
- **Status:** **PARTIAL** — Route days/windows exist; no provider service-period schedule contract.

## FR-062 — Must

**Requirement:** The system shall assign a service/route to vehicle and driver for a specific trip/run.

- **Role:** Manager/Driver
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Dated route runs retain vehicle and driver assignment. Explicit recurring allocation to runs remains incomplete.

## FR-063 — Must

**Requirement:** The system shall validate selected pickup/drop stops against the service route.

- **Role:** Manager/Driver
- **Backend/API:** backend/app/routers/routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx
- **Data:** Route, Stop, Trip
- **Tests:** backend/tests/test_routing.py; test_route_updates.py
- **Runtime:** Portal startup only; no full acceptance demo
- **Status:** **COMPLETE** — Route stop validation is present and has focused backend tests.

## FR-064 — Should

**Requirement:** The system should show planned stop sequence and expected times to driver and authorized guardians.

- **Role:** Manager/Driver
- **Backend/API:** backend/app/routers/routes.py; trips.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/DriverDashboard.jsx
- **Data:** Route, Stop, Trip
- **Tests:** backend/tests/test_routing.py; test_route_updates.py
- **Runtime:** Portal startup only; no full acceptance demo
- **Status:** **PARTIAL** — Ordered stops are visible; expected times and recurring context are partial.

## FR-070 — Must

**Requirement:** Drivers shall view their own independent trips and enterprise-assigned trips in the selected context.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/driver_marketplace.py; backend/app/routers/auth.py
- **Frontend:** marketplace_panel.dart; RoleEntryScreen; DriverMarketplacePanel; AdminDashboard
- **Data:** DriverVerificationProfile; DriverEmailVerificationToken; OrganizationDriverMembership; Vehicle; ProviderServiceListing
- **Tests:** test_driver_marketplace.py; test_auth.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Driver sees owned trips and independent marketplace controls. A safe independent/enterprise trip selector is missing.

## FR-071 — Must

**Requirement:** A driver shall start/end an assigned trip with timestamp and valid state checks.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; alerts.py; notifications.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; PassengerLiveRoute.jsx; admin map; Flutter mock
- **Data:** Trip, TripLocation, TripStopEvent
- **Tests:** backend/tests/test_trip_lifecycle.py; test_passenger_live_tracking.py; test_notifications.py
- **Runtime:** Health/portal startup only; not full GPS/device workflow
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## FR-072 — Must

**Requirement:** During active trips, driver device shall send GPS coordinates and capture observation time.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Owned active trips accept GPS and store receipt time. Flutter opt-in sends foreground updates. Capture time and physical-device behavior remain unverified.

## FR-073 — Must

**Requirement:** Authorized parents shall view vehicle location during active trips associated with a confirmed recurring arrangement and verified linked child.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Guardian/student tracking checks relationships and eligible recurring trip manifests. Matching requires unambiguous inferred assignment and phone GPS was not exercised.

## FR-074 — Must

**Requirement:** Authorized managers shall view active fleet vehicles on a map.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; alerts.py; notifications.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; PassengerLiveRoute.jsx; admin map; Flutter mock
- **Data:** Trip, TripLocation, TripStopEvent
- **Tests:** backend/tests/test_trip_lifecycle.py; test_passenger_live_tracking.py; test_notifications.py
- **Runtime:** Health/portal startup only; not full GPS/device workflow
- **Status:** **PARTIAL** — Some related code exists; full SRS acceptance and/or end-to-end evidence is incomplete.

## FR-075 — Must

**Requirement:** The system shall identify stale/unavailable GPS updates.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; alerts.py; notifications.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; PassengerLiveRoute.jsx; admin map; Flutter mock
- **Data:** Trip, TripLocation, TripStopEvent
- **Tests:** backend/tests/test_trip_lifecycle.py; test_passenger_live_tracking.py; test_notifications.py
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Trip responses serialize GPS timestamps explicitly in UTC; parent PWA/Flutter and fleet trip views display current, stale or unavailable GPS with last update where available. Affected builds and prior trip timestamp API coverage.
- **Status:** **COMPLETE** — Trip responses serialize GPS timestamps explicitly in UTC; parent PWA/Flutter and fleet trip views display current, stale or unavailable GPS with last update where available. Affected builds and prior trip timestamp API coverage. Physical-device behavior remains unverified under NFR-013.

## FR-076 — Must

**Requirement:** The system shall display route progress and estimated arrival where sufficient data exists.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Live cards show next stop and labeled ETA, with median historical speed when enough samples exist. End-to-end calibration and stale-state evidence remain incomplete.

## FR-077 — Should

**Requirement:** The system should queue location updates during temporary network loss and retry safely.

- **Role:** Driver/Guardian/Manager
- **Backend/API:** backend/app/routers/trips.py; alerts.py; notifications.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; PassengerLiveRoute.jsx; admin map; Flutter mock
- **Data:** Trip, TripLocation, TripStopEvent
- **Tests:** backend/tests/test_trip_lifecycle.py; test_passenger_live_tracking.py; test_notifications.py
- **Runtime:** Health/portal startup only; not full GPS/device workflow
- **Status:** **PARTIAL** — PWA queues some failed sends; durable cross-client retry/capture-time acceptance incomplete.

## FR-080 — Must

**Requirement:** Driver shall record boarding/drop-off against assigned trip.

- **Role:** Driver/Passenger/Guardian
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Driver records pickup or drop-off on an active assigned trip. Focused tests cover ordered transitions and idempotence.

## FR-081 — Must

**Requirement:** Attendance updates shall be limited to passengers on authorized trip manifest.

- **Role:** Driver/Passenger/Guardian
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Manifest access and attendance mutations enforce driver/trip/passenger scope. Focused tracking tests cover role denial and assigned attendance.

## FR-082 — Should

**Requirement:** Guardian should receive boarding/drop-off notification when enabled and available.

- **Role:** Driver/Passenger/Guardian
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Pickup and drop-off call the existing passenger-and-linked-guardian in-app notifier using deduplicated event keys. Focused attendance tests exercise notification emission; external delivery is excluded.

## FR-083 — Should

**Requirement:** System should record stop arrival/departure and dwell time where GPS/geofence or driver action supports it.

- **Role:** Driver/Passenger/Guardian
- **Backend/API:** backend/app/routers/trips.py; models.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; admin portal; Flutter mock
- **Data:** TripStopEvent; no per-passenger AttendanceEvent
- **Tests:** backend/tests/test_trip_lifecycle.py
- **Runtime:** No passenger-manifest attendance device test
- **Status:** **PARTIAL** — Stop-reached events record arrival/dwell derivation; departure/geofence handling incomplete.

## FR-084 — Could

**Requirement:** RFID/NFC attendance shall remain a future hardware integration, not an MVP dependency.

- **Role:** Driver/Passenger/Guardian
- **Backend/API:** backend/app/routers/trips.py; models.py
- **Frontend:** govan-app/src/pages/DriverDashboard.jsx; admin portal; Flutter mock
- **Data:** TripStopEvent; no per-passenger AttendanceEvent
- **Tests:** backend/tests/test_trip_lifecycle.py
- **Runtime:** No passenger-manifest attendance device test
- **Status:** **FUTURE SCOPE** — The SRS explicitly identifies this requirement as future/non-MVP scope.

## FR-090 — Must

**Requirement:** System shall create notifications for booking decisions, trip start/end, approaching pickup, significant delay and safety events.

- **Role:** Users/managers
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Recurring booking decisions emit scoped in-app notifications. Focused transport tests verify delivery and recipient isolation.
- **Status:** **PARTIAL** — Recurring booking decisions emit scoped in-app notifications. Focused transport tests verify delivery and recipient isolation. Full recurring trip-start, trip-end and delay coverage remains incomplete.

## FR-091 — Must

**Requirement:** System shall retain in-app notification history and delivery status where available.

- **Role:** Users/managers
- **Backend/API:** backend/app/notification_service.py; backend/app/routers/notifications.py; alerts.py
- **Frontend:** govan-app/src/components/NotificationsBell.jsx; EmergencyPanel.jsx; admin portal
- **Data:** Notification, EmergencyAlert
- **Tests:** backend/tests/test_notifications.py; test_alerts_and_bookings.py
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Existing persisted in-app history now supports owner-scoped read/unread in API, PWA, Flutter and Admin Web. Focused transport tests toggle owned notifications and reject another user.
- **Status:** **COMPLETE** — Existing persisted in-app history now supports owner-scoped read/unread in API, PWA, Flutter and Admin Web. Focused transport tests toggle owned notifications and reject another user. Delivery is in-app.

## FR-092 — Should

**Requirement:** System should support push notifications on supported devices.

- **Role:** Users/managers
- **Backend/API:** backend/app/notification_service.py; backend/app/routers/notifications.py; alerts.py
- **Frontend:** govan-app/src/components/NotificationsBell.jsx; EmergencyPanel.jsx; admin portal
- **Data:** Notification, EmergencyAlert
- **Tests:** backend/tests/test_notifications.py; test_alerts_and_bookings.py
- **Runtime:** No push/SMS/emergency-contact delivery
- **Status:** **MISSING** — No web-push/FCM/APNs integration found.

## FR-093 — Should

**Requirement:** Paid SMS should be reserved for agreed critical/fallback cases subject to budget and provider terms.

- **Role:** Users/managers
- **Backend/API:** backend/app/notification_service.py; backend/app/routers/notifications.py; alerts.py
- **Frontend:** govan-app/src/components/NotificationsBell.jsx; EmergencyPanel.jsx; admin portal
- **Data:** Notification, EmergencyAlert
- **Tests:** backend/tests/test_notifications.py; test_alerts_and_bookings.py
- **Runtime:** No push/SMS/emergency-contact delivery
- **Status:** **MISSING** — No paid-SMS integration or fallback policy found.

## FR-100 — Must

**Requirement:** Driver or authorized passenger/guardian shall raise SOS from an appropriate interface.

- **Role:** Driver/Guardian/responder
- **Backend/API:** backend/app/routers/alerts.py; backend/app/routers/trips.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; AdminDashboard; SafetyPanel.jsx
- **Data:** EmergencyAlert; ActivityLog; Notification
- **Tests:** test_batch4_tracking.py; test_alerts_and_bookings.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Driver and authorized student SOS are connected. Active-trip guardian SOS creation is not evidenced.

## FR-101 — Must

**Requirement:** System shall notify relevant guardians and authorized organization/provider admins of SOS.

- **Role:** Driver/Guardian/responder
- **Backend/API:** backend/app/routers/alerts.py; backend/app/routers/trips.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; AdminDashboard; SafetyPanel.jsx
- **Data:** EmergencyAlert; ActivityLog; Notification
- **Tests:** test_batch4_tracking.py; test_alerts_and_bookings.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — SOS uses scoped in-app audiences, including eligible recurring passengers and guards through linked guardians. External delivery and full audience matrix are unverified.

## FR-102 — Must

**Requirement:** Authorized responder shall acknowledge and update incident status.

- **Role:** Driver/Guardian/responder
- **Backend/API:** backend/app/routers/alerts.py; backend/app/routers/trips.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; AdminDashboard; SafetyPanel.jsx
- **Data:** EmergencyAlert; ActivityLog; Notification
- **Tests:** test_batch4_tracking.py; test_alerts_and_bookings.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Authorized managers can acknowledge and resolve scoped SOS in Admin Web. Focused tests cover allowed transitions and deny student acknowledgement.

## FR-103 — Should

**Requirement:** System should flag route deviation/unexpected stop where enabled and GPS quality is sufficient.

- **Role:** Driver/Guardian/responder
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Configurable displacement from the ordered stop corridor generates a fleet notification. GPS-quality gating, unexpected-stop detection and real-world tuning are incomplete.

## FR-104 — Must

**Requirement:** Safety screens shall state GoVan alerts do not replace emergency services or human response.

- **Role:** Driver/Guardian/responder
- **Backend/API:** backend/app/routers/alerts.py; backend/app/routers/trips.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; AdminDashboard; SafetyPanel.jsx
- **Data:** EmergencyAlert; ActivityLog; Notification
- **Tests:** test_batch4_tracking.py; test_alerts_and_bookings.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Flutter explains the SOS goes to GoVan and points to emergency services. Consistent disclaimer across all safety entry points is unverified.

## FR-110 — Must

**Requirement:** Authorized managers shall view trips, vehicles, bookings and operational summaries for their scope.

- **Role:** Organization Admin/Fleet Manager/Super Admin
- **Backend/API:** backend/app/routers/reports.py; audit.py; deps.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx
- **Data:** ActivityLog, Trip, Vehicle, Booking
- **Tests:** backend/tests/test_reports.py; test_tenant_access.py
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Fleet Trips now displays a scoped manifest, passenger attendance, last GPS update and stale state. Admin Web lint/build.
- **Status:** **PARTIAL** — Fleet Trips now displays a scoped manifest, passenger attendance, last GPS update and stale state. Admin Web lint/build. No complete fleet analytics acceptance or reconciled recurring assignment view.

## FR-111 — Must

**Requirement:** System shall filter trip history by date, route, vehicle and status.

- **Role:** Organization Admin/Fleet Manager/Super Admin
- **Backend/API:** backend/app/routers/reports.py; audit.py; deps.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx
- **Data:** ActivityLog, Trip, Vehicle, Booking
- **Tests:** backend/tests/test_reports.py; test_tenant_access.py
- **Runtime:** Admin startup only; no report acceptance smoke
- **Status:** **PARTIAL** — Admin trip history filters exist; complete date/vehicle/status contract not verified.

## FR-112 — Must

**Requirement:** System shall audit key administrative and operational actions.

- **Role:** Organization Admin/Fleet Manager/Super Admin
- **Backend/API:** backend/app/routers/alerts.py; backend/app/routers/trips.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; AdminDashboard; SafetyPanel.jsx
- **Data:** EmergencyAlert; ActivityLog; Notification
- **Tests:** test_batch4_tracking.py; test_alerts_and_bookings.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Attendance and deviation are logged. Full recurring decision and SOS acknowledgement actor/history coverage is absent.

## FR-113 — Should

**Requirement:** System should report fleet utilization, on-time performance, ETA error and booking conversion when data exists.

- **Role:** Organization Admin/Fleet Manager/Super Admin
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Fleet summaries and demo utilization exist. On-time performance, ETA error and conversion reporting are incomplete.

## FR-120 — Should

**Requirement:** MVP shall display agreed fare and booking/payment status where manually recorded or supplied by provider.

- **Role:** Parent/provider
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Discovery displays monthly fare and arrangements display status. An agreed fare snapshot and manual payment status are missing.

## FR-121 — Must

**Requirement:** System shall not store raw card details or payment credentials.

- **Role:** Parent/provider
- **Backend/API:** backend/app/routers/bookings.py; backend/app/models.py
- **Frontend:** govan-app/src/pages/PassengerDashboard.jsx; admin portal
- **Data:** Booking; no payment/credential entity
- **Tests:** backend/tests/test_booking_lifecycle.py
- **Runtime:** No gateway/payment smoke
- **Status:** **COMPLETE** — No raw card/payment credential schema or gateway was found; requirement is satisfied by absence of storage.

## FR-122 — Could

**Requirement:** Online gateway, invoices, refunds and provider settlements are future integrations unless separately approved.

- **Role:** Parent/provider
- **Backend/API:** backend/app/routers/bookings.py; backend/app/models.py
- **Frontend:** govan-app/src/pages/PassengerDashboard.jsx; admin portal
- **Data:** Booking; no payment/credential entity
- **Tests:** backend/tests/test_booking_lifecycle.py
- **Runtime:** No gateway/payment smoke
- **Status:** **FUTURE SCOPE** — The SRS explicitly identifies this requirement as future/non-MVP scope.

## FR-130 — Must

**Requirement:** System shall display provider verification status and service details to parents.

- **Role:** Parent/provider/Super Admin
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Parent discovery surfaces only active, verified providers and returns a safe verification label and service details. Synthetic search tests cover the response.

## FR-131 — Should

**Requirement:** A parent should report an inaccurate listing or service issue.

- **Role:** Parent/provider/Super Admin
- **Backend/API:** backend/app/routers/organizations.py; bookings.py; models.py
- **Frontend:** GOVAN-WEBSITE/INDEX.HTML; govan-app/src/pages/PassengerDashboard.jsx
- **Data:** Organization/Route/Booking; no marketplace listing
- **Tests:** backend/tests/test_routing.py; test_booking_lifecycle.py
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Parent PWA submits a report from a verified listing or an owned recurring arrangement. API persists the report and exposes it to the parent and Super Admin. Focused tests exercise persistence and provider denial; PWA and Admin Web builds passed.
- **Status:** **COMPLETE** — Parent PWA submits a report from a verified listing or an owned recurring arrangement. API persists the report and exposes it to the parent and Super Admin. Focused tests exercise persistence and provider denial; PWA and Admin Web builds passed. Support inbox records intake; resolution tooling is outside this requirement.

## FR-132 — Should

**Requirement:** System should provide a support/complaint record linked to booking or trip where applicable.

- **Role:** Parent/provider/Super Admin
- **Backend/API:** backend/app/routers/organizations.py; bookings.py; models.py
- **Frontend:** GOVAN-WEBSITE/INDEX.HTML; govan-app/src/pages/PassengerDashboard.jsx
- **Data:** Organization/Route/Booking; no marketplace listing
- **Tests:** backend/tests/test_routing.py; test_booking_lifecycle.py
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. Scoped support inbox links a report to a marketplace listing or recurring arrangement and hides message content from organization audit lists. Focused complaint workflow and access tests.
- **Status:** **PARTIAL** — Scoped support inbox links a report to a marketplace listing or recurring arrangement and hides message content from organization audit lists. Focused complaint workflow and access tests. No linkage to legacy dated bookings or individual trips yet.

## FR-133 — Must

**Requirement:** Provider cannot advertise seats beyond configured capacity minus active reservations.

- **Role:** Parent/provider/Super Admin
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — Discovery clamps advertised availability to remaining listing/vehicle capacity and overlapping confirmed allocation. Focused tests cover seat exhaustion and release.

## NFR-001 — Not assigned in SRS

**Requirement:** Performance: Common dashboard/API operations target ≤2.5 seconds at p95 under normal pilot network, excluding external map latency. Verification: Measure representative flows.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **NOT VERIFIED** — Evidence is insufficient to claim implementation or acceptance.

## NFR-002 — Not assigned in SRS

**Requirement:** GPS freshness: Configurable active-trip update interval; nominal pilot target 10–15 seconds. Verification: Check timestamps and stale state.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Flutter sends nominal ten-second foreground updates and shows update time. Configurable interval, stale-state and phone evidence remain open.

## NFR-003 — Not assigned in SRS

**Requirement:** Reliability: Application restart must not lose committed booking/trip records. Verification: Restart/persistence test.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **PARTIAL** — Some related code exists; full SRS acceptance and/or end-to-end evidence is incomplete.

## NFR-004 — Not assigned in SRS

**Requirement:** Network resilience: Do not fabricate current location during outage; queued events preserve capture time. Verification: Disconnect/reconnect test.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Flutter stops sharing on API failure and clears tracking results on a failed poll. Capture-preserving offline replay across apps is incomplete.

## NFR-005 — Not assigned in SRS

**Requirement:** Security: Protected APIs require authentication and server-side role/resource authorization. Verification: Positive/negative RBAC tests.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## NFR-006 — Not assigned in SRS

**Requirement:** Privacy: Only authorized guardians/staff access child and trip data; precise home locations are not public. Verification: Cross-user access tests.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Cross-user trip guards and public discovery redaction have test evidence. Recurring/privacy edge cases and secure evidence handling remain open.

## NFR-007 — Not assigned in SRS

**Requirement:** Integrity: Booking capacity and trip/driver/vehicle constraints enforced transactionally/server-side. Verification: Concurrent/boundary tests.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — SQLite recurring acceptance and dated approvals share a write lock. Comprehensive assignment-conflict and concurrent boundary acceptance remain open.

## NFR-008 — Not assigned in SRS

**Requirement:** Usability: Parent/driver critical tasks have clear labels and minimal steps; SOS prominent during active trip. Verification: Task-based review.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **NOT VERIFIED** — Evidence is insufficient to claim implementation or acceptance.

## NFR-009 — Not assigned in SRS

**Requirement:** Accessibility: Controls/status remain legible on common mobile sizes; status not conveyed by colour alone. Verification: Responsive/UI review.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **PARTIAL** — Some related code exists; full SRS acceptance and/or end-to-end evidence is incomplete.

## NFR-010 — Not assigned in SRS

**Requirement:** Scalability: Data/API support multiple organizations/providers without tenant data mixing. Verification: Tenant-isolation tests.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## NFR-011 — Not assigned in SRS

**Requirement:** Maintainability: Backend, web and mobile remain modular; API contracts documented. Verification: Code review.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **PARTIAL** — Some related code exists; full SRS acceptance and/or end-to-end evidence is incomplete.

## NFR-012 — Not assigned in SRS

**Requirement:** Auditability: Booking decisions, provider verification, trip changes, attendance and SOS record actor/time. Verification: Audit tests.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Attendance and route deviations record actor/time. Recurring decisions and complete incident audit evidence are incomplete.

## NFR-013 — Not assigned in SRS

**Requirement:** Location quality: Show GPS timestamp and stale/unavailable state; ETA is an estimate. Verification: Stale-GPS test.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/trips.py; backend/app/routers/guardian.py; backend/app/notification_service.py
- **Frontend:** role_home_screen.dart; PassengerLiveRoute.jsx; AdminDashboard
- **Data:** Trip; TripLocation; TripStopEvent; ActivityLog; Notification
- **Tests:** test_passenger_live_tracking.py; test_batch4_tracking.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 5B focused API fixtures, affected builds and local HTTP smoke. GPS timestamps are serialized in UTC and affected screens label stale/unavailable state and estimated ETA.
- **Status:** **PARTIAL** — GPS timestamps are serialized in UTC and affected screens label stale/unavailable state and estimated ETA. Physical-device stale-GPS acceptance, threshold consistency, and sensor accuracy remain unverified.

## NFR-014 — Not assigned in SRS

**Requirement:** Backup/recovery: Before live pilot define backup frequency, restore procedure and owner. Verification: Restore drill.

- **Role:** All roles/system
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/bookings.py; backend/app/routers/trips.py
- **Frontend:** TransportArrangements.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** TransportArrangement; ProviderServiceListing; Booking; Trip
- **Tests:** test_transport_arrangements.py; test_booking_lifecycle.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **NOT VERIFIED** — Consistent SQLite backups and migrated record preservation have evidence. A pilot restore drill, owner and schedule remain unverified.

## NFR-015 — Not assigned in SRS

**Requirement:** Configuration: Secrets and environment URLs excluded from source control. Verification: Repository review.

- **Role:** All roles/system
- **Backend/API:** backend/app/auth.py; backend/app/deps.py; backend/app/database.py; backend/app/models.py
- **Frontend:** admin-web/src/pages/AdminDashboard.jsx; govan-app/src/pages/*; GoVan-main/lib/features/shared/*
- **Data:** backend/alembic/versions/*.py; backend/app/models.py
- **Tests:** backend/tests/test_auth.py; test_tenant_access.py; test_alembic_baseline.py
- **Runtime:** Prior stable-baseline validation only; no requirement-specific re-run
- **Status:** **COMPLETE** — Implementation and focused tests support the requirement at its stated scope.

## AI-001 — Should

**Requirement:** System should group pickup points geographically using K-Means or DBSCAN.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **COMPLETE** — K-means and geographic DBSCAN run on actual coordinate inputs in the synthetic demo. Focused DBSCAN tests cover cluster grouping and noise.

## AI-002 — Should

**Requirement:** System should generate optimized stop order/route using a routing graph and optimizer such as OR-Tools.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Optional OR-Tools integration and nearest-neighbor fallback exist. Wheel download timed out, so executable solver acceptance and road-graph optimization are unverified.

## AI-003 — Must for demo

**Requirement:** Optimization shall preserve supplied capacity, pickup/drop constraints and time windows.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — The comparison checks capacity, preserves fixed endpoints and leaves unsupported intermediate-drop routes unchanged. Solver execution, time windows and general precedence are unverified.

## AI-004 — Should

**Requirement:** System should estimate arrival using route distance, speed/history and current location.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — ETA uses current location, routing distance and median completed-trip speed when the history threshold is met. Focused tracking tests cover ETA output; historical calibration error and device performance remain unverified. This is not trained ML.

## AI-005 — Should

**Requirement:** System should rank services using pickup proximity, destination, schedule, price and available seats.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/routers/transport_arrangements.py; backend/app/routers/driver_marketplace.py
- **Frontend:** TransportDiscovery.jsx; marketplace_panel.dart; AdminDashboard
- **Data:** ProviderServiceListing; Vehicle; DriverVerificationProfile
- **Tests:** test_transport_arrangements.py; test_driver_marketplace.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Rule-based ranking uses text compatibility, fare, listing distance, remaining seats and schedule inputs. Coordinate proximity and ranking acceptance across representative routes are missing.

## AI-006 — Should

**Requirement:** System should flag possible route deviation, delay or unusual stop using configurable thresholds.

- **Role:** Organization Admin/Fleet Manager
- **Backend/API:** backend/app/tracking_intelligence.py; backend/app/routers/demo.py; backend/app/routers/trips.py; backend/app/routers/transport_arrangements.py
- **Frontend:** AdminDashboard Demo Control Center; parent discovery and live-trip cards
- **Data:** Synthetic demo stops; Trip history; ProviderServiceListing
- **Tests:** test_batch4_tracking.py; test_demo.py; test_passenger_live_tracking.py; test_transport_arrangements.py (workflow evidence; gaps in rationale)
- **Runtime:** Batch 1–4 checkpoint evidence: recorded synthetic API tests, affected builds and local HTTP smoke; no new run in 5A.
- **Status:** **PARTIAL** — Configurable geographic corridor deviation and existing delay detection are implemented. Geofence/stop anomaly tests and threshold field validation remain incomplete.
