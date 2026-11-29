import '../api_auth.dart';

/// Phone-OTP and password-reset operations.
///
/// The FastAPI backend does not expose these endpoints yet, so the app uses
/// [PreviewAuthExtrasService] (simulated, accepts code 123456) to let the UI
/// be tested end to end. When the endpoints exist, implement this interface
/// with `authService.api.request(...)` and swap the [authExtras] instance.
abstract class AuthExtrasService {
  Future<void> sendOtp(String phone);
  Future<void> verifyOtp(String phone, String code);
  Future<void> requestPasswordReset(String email);
  Future<void> resetPassword({
    required String email,
    required String code,
    required String newPassword,
  });
}

class PreviewAuthExtrasService implements AuthExtrasService {
  static const previewCode = '123456';
  static const _latency = Duration(milliseconds: 700);

  @override
  Future<void> sendOtp(String phone) async {
    // TODO(backend): POST /auth/phone/send-otp  {phone}
    await Future<void>.delayed(_latency);
  }

  @override
  Future<void> verifyOtp(String phone, String code) async {
    // TODO(backend): POST /auth/phone/verify-otp  {phone, code}
    await Future<void>.delayed(_latency);
    if (code != previewCode) throw ApiFailure('Invalid verification code.');
  }

  @override
  Future<void> requestPasswordReset(String email) async {
    // TODO(backend): POST /auth/forgot-password  {email}
    await Future<void>.delayed(_latency);
  }

  @override
  Future<void> resetPassword({
    required String email,
    required String code,
    required String newPassword,
  }) async {
    // TODO(backend): POST /auth/reset-password  {email, code, new_password}
    await Future<void>.delayed(_latency);
    if (code != previewCode) throw ApiFailure('Invalid or expired reset code.');
  }
}

final AuthExtrasService authExtras = PreviewAuthExtrasService();
