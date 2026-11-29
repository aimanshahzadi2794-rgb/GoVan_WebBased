# Flutter Mobile Audit

## Authentication integration

The reviewed API client is `GoVan-main/lib/features/shared/api_auth.dart`.

- Debug builds default to `http://192.168.1.21:8000`, matching the requested physical-device LAN endpoint. Profile/release builds require `--dart-define=API_BASE_URL=...`; a development LAN URL is not the release default.
- Registration posts JSON `{name,email,password,role}` to `/auth/register`, then logs in. Backend schema accepts those fields for passenger/driver/guardian.
- Login posts form-encoded `username` and `password` to `/auth/login`, matching `OAuth2PasswordRequestForm`.
- JWT token is stored via `flutter_secure_storage`; restore reads it and calls `/auth/me`; 401 clears token. Logout clears secure storage.
- User role maps passenger → student, guardian → guardian, driver → driver. Management accounts are denied mobile routing.
- API failures normalize status/network errors into user-facing messages. Android debug manifest allows cleartext HTTP, suitable only for LAN development; production deployment should use HTTPS.

Prior verification: `flutter analyze --no-pub` completed with no issues, and `flutter test test/auth_and_entry_test.dart --no-pub` had five passing tests. These tests validate client-level auth behavior with test doubles; no physical Android device was used.

## Transport feature gap

`main.dart` restores API auth and routes roles to `RoleHomeScreen`. That screen imports and uses `MockTransportRepository.instance`; the repository has fixed sample children, routes, trips, bookings, notifications, and driver profile, and mutates in-memory lists only. SOS, bookings, stop attendance, trip state, and notifications shown there do not call FastAPI or persist. This makes the Flutter transport features **Mock/demo only**, despite the authenticated user being real.

There is also an older `lib/controllers/auth_controller.dart` flow backed by `GetStorage` that stores user records and plaintext passwords locally. It is not the entry route selected by the current `main.dart`, but it remains in source and should be removed/isolated only as part of an approved cleanup. Do not confuse it with the current secure API auth path.

## Test outcome caveat

During this audit, a fresh `flutter analyze` + targeted test command did not emit output within the observed polling period. The prior completed check is the reliable result; see `08_TEST_RESULTS.md`. Flutter analyze/test should be rerun in a known-good environment after any approved implementation. Physical-device connectivity, cleartext policy, and API response UX remain unverified.
