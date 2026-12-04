# Role and Permission Matrix

This is a proposed default-deny matrix for new marketplace APIs. Existing organization flows continue under current dependencies until deliberately migrated. “Scoped” means the server confirms owner, membership, resource, action and effective dates on every request.

| Resource/action | Super Admin | Fleet Manager / Organization Admin | Independent driver | Enterprise-affiliated driver | Enterprise-managed driver | Parent/Guardian | Student/Passenger |
|---|---|---|---|---|---|---|---|
| User identity/auth | Bootstrap/admin operations only; cannot impersonate | Own user; cannot change platform role | Own account | Own account | Own account | Own account | Own account if enabled |
| Driver profile | Read review subset for verification; no routine unrelated profile access | Read only fields needed for active org membership | CRUD own non-reviewed fields | Own profile; org sees only authorized work fields | Own profile; org sees work fields delegated by membership | None | None |
| Driver documents | Review provider documents through audited access | No access by default; approved status summary only if required | Submit/view own metadata; replace own docs | Own docs; enterprise receives verification status only | Own docs; enterprise receives status only | None | None |
| Provider status | Approve/reject/suspend/reinstate globally; audit | Read status for scoped providers; cannot self-approve | Manage own submission/profile; cannot approve | No access unless provider owner | No access unless provider owner | Read public verification label only | Read public label if enabled |
| Organization | Platform administration; sensitive actions audited | Own org only | Public listing/scope only; no tenant administration | Read/write resources expressly granted by membership | Manage only expressly assigned enterprise resources | Public organization/service details only | Own permitted service context only |
| Membership | Platform support only if policy permits; never silently grant consent | Invite, grant within template, suspend/revoke own org memberships | Accept/decline own; view own; no self-grant | Accept/decline own; exercise explicit grants | Accept/decline own; exercise explicit grants | None | None |
| Independent provider context | Review provider record, not unrelated operations | Deny | Own provider, listing, approved vehicles and personal work | Separate independent context remains private | Separate independent context remains private | Search public verified services | No provider controls |
| Vehicles | Platform metadata only; no ownership transfer without approved workflow | Manage assigned org vehicles/resources | Manage own vehicles and assignments | Own vehicles; enterprise acts only under explicit assignment | Org manages only assigned/owned vehicles per agreement; personal fleet remains private | No private identifiers beyond approved listing/trip | No private vehicle identifiers |
| Service listing | Review/approve platform compliance | Manage org provider listings within tenant | Create/manage own listing when verified | Manage own independent listing; org membership alone does not transfer ownership | Enterprise listing only for org-owned/explicitly managed service | Read public details and request arrangement | Read permitted service/trip info only |
| Fare | Configure platform rate policy only if delegated; audit | Set provider fare for own listing | Set final fare; see advisory recommendation | Set own listing fare; enterprise cannot change without grant | Manage org listing fare only within permission | View quoted fare/basis; accept/cancel per policy | No financial administration |
| Trips/assignments | Case-based incident/review scope only; audit | Own tenant/listing assignments only | Own independent trips | Only trips assigned through active membership; no unrelated org/customer/earnings | Only explicitly managed resources and work trips | Only active authorized trip for linked child | Own assigned trip details only |
| Passenger/manifests | No routine passenger data; case-based incident permission | Own organization run manifests only | Own passengers for assigned independent run | Manifest entries for assigned work only | Assigned enterprise manifests only | Only linked child’s arrangement/trip | Own record only |
| Attendance | Review/audit case-based | Correct only scoped trip under policy | Record on own assigned run | Record for assigned run only | Record for assigned run only | Read own child events | Read own event if enabled |
| Location | No general live location; audited incident access only | Active scoped fleet runs; last-update metadata | Own active trip location | Only assigned enterprise trip | Only assigned work trip | Live location only for linked child and active authorized run | Only own run if enabled |
| Booking/arrangement | Aggregate or authorized dispute review | Decide requests for scoped listing | Provider decides requests for own listing | Decision only on owned listing; no enterprise access by default | Decide only for enterprise listing within grants | Create/view/cancel own verified child arrangements | No booking control unless approved |
| SOS/incidents | Review platform incidents under audit | Respond to own tenant/listing incidents | Raise/see own alert and response | Raise/see own active trip alert | Raise/see assigned work alert | Raise and view own-child event | Raise if enabled; own event only |
| Audit logs | Platform scope; sensitive access audited | Own tenant scope | Own provider actions only | Own action history | Own org-work actions | No admin audit | No admin audit |

## Authorization rule sequence

For every protected object/action, server must:

1. Resolve authenticated User from JWT subject; ignore JWT role claims as current authority and reload active account.
2. Resolve target object and owner/provider/organization/assignment. Return 404 for out-of-scope objects where enumeration risk exists.
3. Require active organization/provider and, for enterprise driver work, a membership for this driver+organization with active status, accepted_at set and current time within effective_from/to.
4. Require an explicit permission row matching action/resource and scope. Default deny if absent or expired.
5. Require driver verification for independent listing/dispatch; enterprise assignment follows explicit org verification policy.
6. For parent/student/location endpoints, verify GuardianLink state, passenger identity, active arrangement/run, time window and trip relationship. A child ID alone is not proof.
7. Recheck inside mutation transaction; lock membership/resource/capacity. Revocation updates membership/version and blocks the next protected call.
8. Log sensitive admin/provider/membership/assignment/booking/attendance/SOS decisions with actor, scope, resource, time and non-sensitive reason code. Do not log credentials, raw tokens, document URLs or precise coordinates unless separately approved.

Context selection changes navigation/default filters only; it cannot change role, membership, provider ownership, permissions or JWT claims. A stale context receives 403/404 after membership expiry/revocation.

## Legacy compatibility

Legacy organization-bound driver calls may continue using existing User.organization_id checks while those endpoints are supported. New marketplace endpoints must not inherit that access automatically. No old user is converted into an accepted OrganizationDriverMembership without explicit acceptance.
