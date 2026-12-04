# Frontend and UI Audit

## Screen-family inventory and design coverage

Estimate: **10/15 = 66.7%** of assessed families have a substantive interface. A present screen is not equivalent to SRS functionality, accessibility, usability or responsive acceptance.

| Screen family | Role/app | Evidence and SRS fit |
|---|---|---|
| Sign-in/signup | All; Flutter, PWA, Admin | `GoVan-main/lib/screens/auth/`, `lib/features/shared/role_entry_screen.dart`, `govan-app/src/pages/Login.jsx`, `admin-web/src/pages/Login.jsx`. API login exists; independent driver signup is blocked. |
| Super Admin | Super Admin; Admin Web | `admin-web/src/pages/AdminDashboard.jsx`, organization/application tab. Onboarding exists; marketplace moderation/incidents incomplete. |
| Organization/Fleet Manager | Managers; Admin Web | Dashboard overview, vehicles, drivers, routes, trips, bookings, users, reports, alerts, audit and demo. Enterprise breadth, no provider listing workflow. |
| Vehicle management | Managers; Admin Web | CRUD/status/fleet summary in `AdminDashboard.jsx`; owner/client split incomplete. |
| Route/stop editor | Managers; Admin Web | Route form and ordered coordinate stops; recurring service contract absent. |
| Trip lifecycle/history | Manager and driver; Admin + PWA | Trip creation/history/map and driver trip actions; dated enterprise model. |
| Booking management | Parent and managers; PWA + Admin | API-connected date request/approve/reject; not recurring arrangement. |
| Parent search/discovery | Parent; PWA + Flutter | PWA route/date browsing and Flutter mock route list; revised filters/provider comparison missing. |
| Guardian linked-child view | Guardian; PWA + Flutter | `GuardianDashboard.jsx`; Flutter mock child selection. Consent lifecycle and API sync incomplete. |
| Live tracking | Parent/manager; PWA + Admin | `PassengerLiveRoute.jsx`, map views and APIs; heuristic ETA; Flutter mock. |
| Driver operations | Driver; PWA + Flutter | `DriverDashboard.jsx` connects trip/GPS; Flutter role home is mock. |
| Independent provider | Independent driver; all apps | No dedicated workspace or verified provider flow. |
| Organization member request | Members; Flutter/PWA/Admin | Organization-scoped request/review present; not independent driver registration. |
| Attendance/SOS | Driver/guardian/managers | PWA stop/SOS paths; Flutter local demo; per-passenger attendance absent. |
| Support/payment | Parent/provider | No support/complaint workflow; FR-122 gateway is future scope. |

The 10 counted families are auth, Super Admin, enterprise admin, vehicle, route, trip, dated booking, linked-child, tracking and shared driver/member/SOS operations. The five not adequately designed for SRS 2.2 are independent provider, marketplace discovery, recurring arrangement, per-passenger attendance and support/payment. This internal ratio should be recalculated if the approved screen inventory changes.

## App integration

### Flutter (`GoVan-main/`)

`lib/features/shared/api_auth.dart` supports build-time API URL, backend login/`/auth/me`, secure token storage/session restore and organization signup request. Transport role home screens use `MockTransportRepository`; bookings, children, assignments, notifications, GPS/route state and SOS are sample/local state. Prior compact/standard layout validation and 15 passing tests are inherited from stabilization, not rerun. No marketplace or independent driver flow is connected end-to-end.

### Parent PWA (`govan-app/`)

Role routing and APIs connect login, route/date booking, guardian linked-child list, driver trip start/end/location, stop events, browser tracking, notifications and SOS. Evidence: `src/pages/PassengerDashboard.jsx`, `GuardianDashboard.jsx`, `DriverDashboard.jsx`, `components/PassengerLiveRoute.jsx`, `src/api.js`. This is a legacy date-booking system, not the SRS recurring marketplace. Bearer tokens are stored in `localStorage`.

### Admin Web / Super Admin (`admin-web/`)

`src/pages/AdminDashboard.jsx` provides broad API-connected organization operations; Super Admin has application/organization controls and managers have vehicle, driver, route, trip, dated booking, reports, alerts and audit tabs. Prior lint/build passed. A shared dashboard is not an independent driver/provider portal.

### Public website (`GOVAN-WEBSITE/`)

`INDEX.HTML` is a responsive static marketing/entry page; `config.js` defaults to local HTTP admin/API origins. It has no direct API-backed contact/application intake. Production HTTPS/origins/deep links were not tested. Some marketing copy suggests booking/tracking capability beyond the complete revised workflow.

## UI verification gaps

Build/lint and compact Flutter checks do not establish screen-by-screen usability. Loading/empty/error states, API error mapping, accessibility labels/keyboard, stale/offline state, every role's navigation and deployed SPA behavior need acceptance review. This audit did not run a browser-wide or physical-device test.
