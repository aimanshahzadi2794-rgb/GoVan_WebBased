# FYP Report and Market Validation Gaps

## Available project evidence

Repository materials include `README.md`, `DEVELOPMENT_STATUS.md`, `TESTING_REPORT.md`, `DEMO_SETUP.md`, `GoVan-main/FEATURE_PARITY.md`, prior `PHASE_2_CORE_AUDIT/` documents and technical docs on API, architecture, data integrity, booking lifecycle, AI and migrations. These are useful implementation evidence, but some predate the integrated stable ref and revised SRS; reconcile dates and claims before submission.

## First six chapter mapping (provisional)

The official university report template was not supplied. This is provisional; confirm against the department template and supervisor.

| Likely chapter | Available material | Missing evidence/work |
|---|---|---|
| 1. Introduction/problem | GoVan overview, Lahore school transport positioning in SRS/README | Problem evidence, stakeholder population, approved scope, measurable objectives and academic framing. |
| 2. Literature/market/related work | Architecture and SRS product description | Dated competitor analysis, sourced sizing, local alternatives, customer segmentation and academic citations. |
| 3. Requirements/methodology | SRS v2.2, prior audits, feature parity, tests | Approved baseline, stakeholder method, use cases, priorities and maintained traceability. |
| 4. Business model/validation | Provisional revenue assumptions in project docs/SRS | Interview/survey protocols/results, willingness-to-pay evidence, pilot commitment; distinguish hypothesis from evidence. |
| 5. Design/architecture | API/mobile/web architecture, schema/migration docs, design system | Updated UML/use-case/activity/sequence diagrams, ERD aligned to domain and new role UI flows. |
| 6. Implementation/testing | Source, automated tests, inherited test/build results, demo guide | Reproducible environment, requirement-to-test links, end-to-end acceptance, limitations and evidence artifacts. |

## Market validation not evidenced

No primary records of parent/guardian, student, school, fleet manager or independent driver interviews; no survey results; no documented child-safe pilot; no validated competitor price comparison; no sourced TAM/SAM/SOM, CAC, adoption or revenue proof. Do not invent them. Commission, subscriptions, fares, payment collection and market expansion remain assumptions/open decisions in Appendix B.

## Technical report artifacts to prepare after baseline approval

- Approved SRS and RTM with source symbols, tests and evidence links.
- Context, use-case, sequence, deployment, role-permission and ER diagrams.
- ERD for provider ownership, accepted memberships, listings, recurring arrangements, reservations, trips, guardian links and attendance.
- Responsive UI flows for independent provider and search-first parent.
- Test report separating unit/API/integration/browser/device/security/pilot evidence.
- Consent, GPS retention, incident response and backup/restore plan.

Do not claim the implementation exceeds 80%: strict verified completion is below that threshold. Successful builds/tests do not equal feature acceptance; synthetic demonstrations are not market validation; route heuristics are not validated AI. The SRS says formal approval is pending.
