# Business Model and Role Workflow Audit

## Revised hybrid model fit

The SRS describes B2B2C school transport plus independent provider discovery. Current code is strongest as an organization-owned operations dashboard: staff administer vehicles, routes, dated trips, bookings and alerts. No independent driver supply domain exists. The data model is organization-centric and does not represent one driver acting independently and through multiple accepted enterprise memberships.

The SRS is proposed and approval-pending. Appendix B decisions—provider scope, recurring period, fares/cancellation, guardian verification, retention, maps, SOS response and enterprise permissions—need supervisor/pilot confirmation before schema freezes.

## Role workflow readiness

| Role | Existing path | Missing SRS path | Readiness |
|---|---|---|---|
| Super Admin | Bootstrap → login → review verified application → approve/reject → provision Fleet Manager; organization view and audit | Provider listing moderation, complete incident/support operations | Partial; strongest workflow. |
| Organization Admin / Fleet Manager | Provision/activate or member request → manage users, vehicles/routes → create dated trip → approve dated bookings → reports/alerts | Provider listings, recurring inventory, run capacity and comprehensive assignment collision rules | Partial enterprise demo. |
| Enterprise driver | PWA login → assigned trips → start/end, browser GPS and stop event | Accepted membership context, scoped revocation, per-passenger attendance and Flutter sync | Partial PWA; Flutter demo only. |
| Independent driver | No dedicated self-registration | Account/profile/document checks, owned vehicle, coverage/listing/fare, independent and enterprise contexts | Not demonstrable; critical gap. |
| Parent/Guardian | Login, linked-child list, legacy dated route/booking, PWA tracking/notification/SOS | Search-first marketplace, price/provider comparison, verified child and recurring arrangement without daily request | Partial legacy PWA; revised core journey missing. |
| Student/Passenger | Passenger login/date booking/tracking in PWA; Flutter local demo | Manifest attendance and privacy; separate login is optional under SRS | Limited; no full acceptance demo. |

## Enterprise transport

Applications, verified applicant email, Super Admin approval/rejection, Fleet Manager provisioning/activation and organization member requests exist. Vehicle/driver management, routes, trips, dated booking decisions, alerts and reports are implemented for organization workflows. SMTP is conditional and real delivery was not tested. Assignment remains organization-scoped rather than an explicit provider contract/vehicle ownership relationship. Reports do not cover every required metric definition.

## Independent transport supply

Independent driver signup is deliberately disallowed. No driver document verification, driver-owned vehicle, service listing, route coverage, seats, fare recommendation, multi-organization membership, permissioned context switching or inquiry workflow was found. This is a product gap, not a reason to enable unrestricted driver registration.

## Parent/student demand

The parent surface can browse routes/book by service date and show linked-child tracking, but the revised SRS requires pickup/destination/location/budget/schedule search and a provider-approved recurring arrangement. Current date-booking semantics risk presenting daily ride-hailing that the revised MVP excludes. No marketplace listing or recurring-period inventory exists.

## Business validation evidence

Project documentation provides architecture and feature statements, not primary market proof. No interview/survey records, pilot commitments, validated competitor prices, adoption evidence, willingness-to-pay results or sourced TAM/SAM/SOM were found. Commission, subscription, fares, payment collection and expansion remain hypotheses/open decisions in the SRS.
