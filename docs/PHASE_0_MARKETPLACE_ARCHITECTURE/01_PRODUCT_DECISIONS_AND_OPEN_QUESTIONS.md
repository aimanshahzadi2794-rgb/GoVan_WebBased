# Product Policies, Decisions and Open Questions

Status for every policy below: proposed design input only. Nothing here is supervisor-approved. Requirement references point to SRS v2.2.

| ID | Proposed policy | SRS fit / implementation fit | Approval needed / recommended resolution |
|---|---|---|---|
| D-01 | One personal identity per driver | Consistent with FR-051, FR-056 and unique User email. | Confirm duplicate-account linking and recovery process; never auto-merge on name/phone. |
| D-02 | Independent driver registration without mandatory organization | Required by FR-051/055; conflicts with current /auth/register, which rejects drivers in favor of organization signup. | Approve a separate provider onboarding route and verification gate; preserve existing member-signup policy. |
| D-03 | Independent driver verification | Supports FR-010, FR-014, FR-055. Existing organization applications require verified email before approval. | Approve evidence types, reviewer checklist, expiry/recheck policy and allowed transitions. |
| D-04 | Super Admin verifies independent providers | Consistent with FR-010/014 and current Super Admin authority. | Confirm separation between email verification and identity/license review; define sensitive-document reviewer access. |
| D-05 | Explicit accepted enterprise memberships | Required by FR-056/057; current OrganizationMemberRequest creates an org-bound account but has no multi-membership or driver acceptance lifecycle. | Approve manager invitation and driver acceptance; decide whether drivers may request membership. |
| D-06 | Independent, affiliated and managed contexts | SRS 6 and 8.8 distinguish these. Current User has one role/org_id and no context model. | Approve permission templates for affiliated vs managed and who controls each vehicle/listing field. |
| D-07 | Multiple organization memberships with collision prevention | Consistent with FR-056/058, but unsupported by scalar User.organization_id. | Approve simultaneous membership/schedule policy; deny conflicting driver/vehicle work across contexts. |
| D-08 | Shared driver dashboard with context switching | SRS 9.2 requires one login/shared dashboard. | Approve visibility and context labels. Context selection is not authorization. |
| D-09 | Separate vehicle owner from enterprise assignment | Required by FR-013/053; current ownership_type plus organization_id is not sufficient ownership history. | Confirm owner types and assignment approval authority. |
| D-10 | Membership-scoped default-deny permissions | Required by FR-057. Current dependency supports one role and direct organization scope. | Approve permission templates, least-privilege defaults and review cadence. |
| D-11 | Enterprise cannot access unrelated independent data | Explicit FR-057/privacy requirement. | Accept as hard security invariant; define permitted shared fields for a contracted trip. |
| D-12 | Revocation blocks future enterprise access | Explicit FR-057/8.8. | Accept immediate server-side revocation; retain authorized historical records under an approved retention policy. |
| D-13 | Parent search-first discovery | SRS 9.1/FR-033; conflicts with current PWA date-route booking. | Approve parent landing-priority change while keeping dated legacy contracts during transition. |
| D-14 | Pickup/destination/location/schedule/min/max fare filters | FR-033 and fare rules. | Define distance method, currency, fare comparability, inclusive boundaries and location-permission fallback. |
| D-15 | Recurring arrangements instead of mandatory daily booking | FR-040/044; current Booking.service_date is not recurring. | Approve service period, renewal/expiry, recurrence days, cancellation cutoff and per-run manifests. |
| D-16 | Monthly fare as default, configurable periods | SRS requires fare basis to be stated but does not specify a monthly default. | Explicitly approve monthly default or select pilot-configured period. Keep period configurable in schema. |
| D-17 | Fare recommendation advisory; provider sets final fare | FR-059 says provider may set the final fare and rates are unvalidated. | Confirm formula/rate owner/currency and disclosure; make no market-rate claim without validation. |
| D-18 | Payment gateway remains future scope | Consistent with FR-122 and SRS scope. | Keep out of MVP unless separately approved with risk/reconciliation design. Manual payment status (FR-120) is separate. |
| D-19 | Preserve existing dated booking contracts | User-proposed compatibility constraint; SRS retains existing auth but does not specify API versioning. | Approve compatibility adapters and shared inventory rules. Do not reinterpret old bookings as monthly agreements. |
| D-20 | Guardian verification, consent and trip-scoped location | FR-021–024, FR-073 and privacy requirements. GuardianLink/trip checks exist partially. | Pilot institution must approve verification/consent; decide revocation, access expiry and location retention. No legal compliance claim is made. |
| D-21 | Named human SOS response | FR-100–104 require notification and human guidance; SRS OD-12 leaves response open. | Pilot partner must name responders, hours, escalation and fallback. GoVan is not an emergency service. |
| D-22 | Provider type and organization representation | SRS permits provider as organization subtype; current Organization has school/university/company/fleet_owner. | Approve whether each organization may publish and who may act for it. Proposed TransportProvider capability layer avoids duplicating Organization. |
| D-23 | Driver documents and storage | SRS requires licence/vehicle verification but not document types or retention. | Approve minimum documents, formats, storage/access, reviewer logging and deletion/expiry. |
| D-24 | Public provider details | Marketplace needs verification/service details; SRS bars public precise home/pickup coordinates. | Approve public fields and generalized coverage precision before discovery UI. |

## Contradictions and compatibility constraints

1. Public independent-driver registration conflicts with current /auth/register policy. Resolve using a separate limited onboarding endpoint; do not open role selection in generic registration.
2. Multiple memberships conflict with one User.organization_id. Keep the scalar as a legacy compatibility anchor; new authorization uses membership records, never a client-selected organization alone.
3. Monthly pricing is not an SRS default. Model a configurable period and confirm the pilot contract before adopting a default.
4. Recurring arrangements and current dated Booking capacity can overbook if they use separate allocators. New listing activation must use a unified capacity ledger and account for eligible legacy bookings for the same run.
5. Explicit membership acceptance means no migration may mark existing drivers accepted merely because organization_id is populated. Preserve existing access through the old contract; request acceptance before new membership privileges.

## Gate before implementation

Obtain supervisor/pilot decisions for D-02–D-07, D-09–D-10, D-15–D-17 and D-19–D-24 before schema/API work. Treat D-11/D-12 as security invariants. If approval differs, revise this design and the SRS traceability before implementation.
