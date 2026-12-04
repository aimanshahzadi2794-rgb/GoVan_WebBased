# Authentication, Security and Privacy Audit

## Preserved policy findings

- FastAPI owns passwords and JWTs. Passwords use Passlib bcrypt; JWTs expire after eight hours (`backend/app/auth.py`).
- Super Admin bootstrap uses configured `GOVAN_ADMIN_BOOTSTRAP_TOKEN`, minimum length, constant-time comparison and serialized first-admin creation (`backend/app/routers/auth.py`). Legacy `admin` is non-privileged and is not automatically promoted. Enable/bootstrap only through an out-of-band protected deployment process.
- `backend/app/deps.py` distinguishes Super Admin from organization managers and applies server-side organization/resource checks. Tests cover legacy-admin denial, tenant access and suspended organizations.
- Application verification, status and activation tokens are purpose-scoped, hashed, expiring and single-use/revocable with public rate limits. Approved policy requires applicant email verified before Super Admin approval. Preserve this gate.
- Organization member requests are organization-scoped; pending sign-in reports approval status; case-insensitive uniqueness is enforced for pending requests.

## Gaps and risks

| Area | Finding | Risk / status |
|---|---|---|
| Independent driver registration | `/auth/register` rejects drivers and routes them to organization member approval. | FR-051/055 gap is deliberate. Build a separate verified flow; do not weaken the gate. |
| Enterprise membership | Current organization member request is not the SRS explicit driver membership lifecycle. | Need accepted permissions, effective periods, revocation and one identity across contexts. |
| Browser sessions | `admin-web/src/api.js`, `govan-app/src/api.js` persist bearer JWT in `localStorage`. | XSS could read tokens; review CSP/XSS protections and secure-cookie/BFF design before public pilot. |
| Flutter sessions | `api_auth.dart` uses secure token storage and `/auth/me` restoration. | Physical device/session behavior was not rerun; transport screens are still mock. |
| Secret configuration | `.gitignore` excludes `.env`; examples are tracked; production requires `GOVAN_SECRET_KEY`. Bootstrap token is separate. | Validate production HTTPS, allowed origins and secret handling without logging or exposing values. Actual local secret contents were not read. |
| Password reset/email | Reset tokens are hashed/expiring/single-use; email sends only if configured. | No real SMTP was tested; account recovery is incomplete without delivery. |
| Guardian/child | Guardian links and protected trips exist; tests exercise access. | Consent, institution-approved verification, revocation evidence, data minimization and retention remain unresolved. |
| GPS privacy | Trip locations have timestamps and scoped APIs; some web UI displays freshness. | Define retention/access expiration; no background mobile or pilot data validation. |
| SOS | Backend persists alert and in-app notifications; admin can resolve. | No external responder/push/SMS delivery or human response SLA was verified. |
| Audit trail | ActivityLog and onboarding/admin events exist. | Review coverage of every sensitive action; exclude secrets/tokens and unnecessary child-location details. |
| Legacy Flutter auth | Active adapter is separate from older GetStorage `AuthController`. | Confirm unused legacy local credential code cannot be reached in release builds. |
| MFA/revocation | No MFA, refresh rotation or session revocation found. | Bearer token lifetime is eight hours; add admin-session hardening for pilot. |

## Pilot blockers

1. Approve guardian/child verification and consent with the pilot institution.
2. Define precise GPS, passenger, SOS and audit retention/access expiration.
3. Verify HTTPS, production secret/bootstrap controls, CORS/client origins and token safety.
4. Name SOS responders and escalation steps; conduct response and restore rehearsals.
5. Connect Flutter tracking and guardian authorization to the same source of truth; test negative cross-account access on disposable data.

## Verification boundary

Prior evidence records auth/tenant tests and synthetic smoke login. This audit did not rerun tests, inspect a live deployment, test SMTP, run penetration tests or access real child/user data. No credentials are included here.
