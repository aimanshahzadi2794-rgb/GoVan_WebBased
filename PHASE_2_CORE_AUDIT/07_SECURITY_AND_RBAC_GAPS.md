# Security and RBAC Gaps

## Controls observed

- Password hashing uses bcrypt through Passlib; JWT has an 8-hour expiry.
- Production startup requires `GOVAN_SECRET_KEY`; inactive users and users in suspended/missing organizations are rejected at auth dependency level.
- Endpoint dependencies distinguish platform administrators from organization managers, and organization queries are scoped. Tenant tests exist.
- Flutter stores its current access token with `flutter_secure_storage` and calls `/auth/me` on restore.
- PWA and admin validate authorization server-side on protected API calls, even though the browser’s cached user determines which UI is initially shown.

## Gaps to prioritize

| Priority | Gap | Impact / evidence |
|---|---|---|
| P0 | Public organization application and approval are absent | Website CTA requires a platform-admin login; public registration rejects organization assignment; no approval flow. |
| P1 | Admin/PWA store bearer JWT in `localStorage` | XSS can read tokens; neither UI revalidates `/auth/me` during initial session restore. |
| P1 | No email delivery for password reset | Forgot-password can create hashed reset record but does not deliver its raw token to the account holder. |
| P1 | Secret fallback in development is process-random | Local dev tokens become invalid after restart; production properly fails without configured secret. |
| P1 | Public HTTP/LAN mobile config | Debug defaults to HTTP LAN address and Android debug permits cleartext. Production requires an HTTPS build-time URL, but deployment config is not verified. |
| P2 | No MFA/refresh/revocation flow observed | Long-lived bearer remains valid until expiry unless user/account state invalidates it; no refresh-token mechanism found. |
| P2 | Role model differs across applications | Flutter maps backend `passenger` to UI `student`; admin/PWA role labels and entry paths need contract tests to prevent drift. |
| P2 | Legacy Flutter local auth persists plaintext passwords | Older `AuthController` uses `GetStorage` and local password comparisons. It is not wired from current `main.dart`, but source remains. |
| P2 | Notifications/SOS do not have external escalation | Backend persists events; Flutter SOS is local-only and there is no push/email/SMS provider. |

## RBAC audit conclusion

Backend RBAC is present and has focused automated coverage, but deployment-level authorization was not tested. Frontend role gates are convenience controls and must not be treated as security boundaries; backend dependencies are the enforcement boundary. Public organization enrollment must be designed with explicit verification and organization-admin provisioning permissions before exposing it.
