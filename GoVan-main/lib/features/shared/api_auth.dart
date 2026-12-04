import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ApiConfig {
  static const _configuredBaseUrl = String.fromEnvironment('API_BASE_URL');

  static String get baseUrl {
    final configured = _configuredBaseUrl.trim();
    if (configured.isEmpty) {
      if (!kDebugMode) {
        throw StateError(
          'Set API_BASE_URL with --dart-define for profile and release builds.',
        );
      }
      if (kIsWeb) return 'http://localhost:8000';
      return switch (defaultTargetPlatform) {
        TargetPlatform.android => 'http://10.0.2.2:8000',
        _ => 'http://127.0.0.1:8000',
      };
    }
    final uri = Uri.tryParse(configured);
    if (uri == null ||
        !uri.hasAuthority ||
        uri.host.isEmpty ||
        !{'http', 'https'}.contains(uri.scheme)) {
      throw StateError('API_BASE_URL must be an absolute HTTP or HTTPS URL.');
    }
    if (kReleaseMode && uri.scheme != 'https') {
      throw StateError('Release builds require API_BASE_URL to use HTTPS.');
    }
    return configured.replaceFirst(RegExp(r'/+$'), '');
  }
}

class ApiFailure implements Exception {
  ApiFailure(this.message, {this.statusCode});
  final String message;
  final int? statusCode;
  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({Dio? dio, required this.tokenProvider})
    : dio =
          dio ??
          Dio(
            BaseOptions(
              baseUrl: ApiConfig.baseUrl,
              connectTimeout: const Duration(seconds: 12),
              receiveTimeout: const Duration(seconds: 15),
            ),
          );
  final Dio dio;
  final Future<String?> Function() tokenProvider;

  Future<Response<dynamic>> request(
    String path, {
    String method = 'GET',
    Object? data,
    bool form = false,
  }) async {
    try {
      final token = await tokenProvider();
      return await dio.request(
        path,
        data: data,
        options: Options(
          method: method,
          contentType: form
              ? Headers.formUrlEncodedContentType
              : Headers.jsonContentType,
          headers: {if (token != null) 'Authorization': 'Bearer $token'},
        ),
      );
    } on DioException catch (e) {
      final status = e.response?.statusCode;
      final detail = _extractDetail(e.response?.data);
      throw ApiFailure(
        status == 401
            ? 'Email or password is incorrect, or your session expired.'
            : status == 403
            ? (detail ?? 'This account is not permitted to use this service.')
            : e.type == DioExceptionType.connectionTimeout ||
                  e.type == DioExceptionType.receiveTimeout ||
                  e.type == DioExceptionType.sendTimeout ||
                  e.type == DioExceptionType.connectionError
            ? 'Unable to reach GoVan. Check the server and network.'
            : (detail ?? 'The server could not complete the request.'),
        statusCode: status,
      );
    }
  }

  static String? _extractDetail(dynamic data) {
    if (data is! Map) return null;
    final detail = data['detail'];
    if (detail == null) return null;
    if (detail is List && detail.isNotEmpty) {
      final first = detail.first;
      if (first is Map && first['msg'] != null) {
        return first['msg'].toString();
      }
      return first.toString();
    }
    return detail.toString();
  }
}

class MobileUser {
  const MobileUser({
    required this.id,
    required this.name,
    required this.email,
    required this.role,
  });
  final int id;
  final String name, email, role;
  factory MobileUser.fromJson(Map<String, dynamic> j) => MobileUser(
    id: j['id'] as int,
    name: j['name'] as String,
    email: j['email'] as String,
    role: j['role'].toString().split('.').last,
  );
}

enum MobileDestination { student, guardian, driver }

MobileDestination? destinationForRole(String role) => switch (role) {
  'passenger' => MobileDestination.student,
  'guardian' => MobileDestination.guardian,
  'driver' => MobileDestination.driver,
  _ => null,
};

class AuthService {
  AuthService({required this.storage, required this.api});
  final TokenStore storage;
  final ApiClient api;
  MobileUser? user;

  Future<MobileUser> login(String email, String password) async {
    final r = await api.request(
      '/auth/login',
      method: 'POST',
      form: true,
      data: {'username': email, 'password': password},
    );
    final json = Map<String, dynamic>.from(r.data as Map);
    final u = MobileUser.fromJson(
      Map<String, dynamic>.from(json['user'] as Map),
    );
    if (destinationForRole(u.role) == null) {
      throw ApiFailure(
        'Management accounts must use the management portal.',
        statusCode: 403,
      );
    }
    await storage.write(json['access_token'] as String);
    user = u;
    return u;
  }

  Future<List<Map<String, dynamic>>> organizationOptions() async {
    final response = await api.request('/auth/organization-options');
    return (response.data as List)
        .map((item) => Map<String, dynamic>.from(item as Map))
        .toList();
  }

  /// Sends a member signup request for organization admin review.
  Future<void> requestOrganizationMembership({
    required String name,
    required String email,
    required String password,
    required String role,
    required int organizationId,
  }) async {
    if (destinationForRole(role) == null) {
      throw ApiFailure(
        'Selected account role is not available in the mobile app.',
        statusCode: 400,
      );
    }
    await api.request(
      '/auth/member-signup',
      method: 'POST',
      data: {
        'name': name,
        'email': email,
        'password': password,
        'role': role,
        'organization_id': organizationId,
      },
    );
  }

  Future<MobileUser?> restore() async {
    if (await storage.read() == null) return null;
    try {
      final r = await api.request('/auth/me');
      final u = MobileUser.fromJson(Map<String, dynamic>.from(r.data as Map));
      if (destinationForRole(u.role) == null) {
        await logout();
        return null;
      }
      user = u;
      return u;
    } on ApiFailure catch (e) {
      if (e.statusCode == 401) {
        await logout();
        return null;
      }
      rethrow;
    }
  }

  Future<void> logout() async {
    await storage.clear();
    user = null;
  }
}

abstract class TokenStore {
  Future<String?> read();
  Future<void> write(String token);
  Future<void> clear();
}

class SecureTokenStore implements TokenStore {
  SecureTokenStore([FlutterSecureStorage? storage])
    : storage = storage ?? const FlutterSecureStorage();
  final FlutterSecureStorage storage;
  static const _key = 'govan_access_token';
  @override
  Future<String?> read() => storage.read(key: _key);
  @override
  Future<void> write(String token) => storage.write(key: _key, value: token);
  @override
  Future<void> clear() => storage.delete(key: _key);
}

final secureTokenStore = SecureTokenStore();
final authService = AuthService(
  storage: secureTokenStore,
  api: ApiClient(tokenProvider: secureTokenStore.read),
);
