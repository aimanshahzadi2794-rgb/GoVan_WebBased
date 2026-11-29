import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smarttransportcoordinationsystem/app/widgets/govan_logo.dart';
import 'package:smarttransportcoordinationsystem/features/shared/api_auth.dart';
import 'package:smarttransportcoordinationsystem/features/shared/models.dart';
import 'package:smarttransportcoordinationsystem/features/shared/role_entry_screen.dart';
import 'package:smarttransportcoordinationsystem/features/shared/role_home_screen.dart';

class _MemoryTokenStore implements TokenStore {
  String? _token;

  @override
  Future<void> clear() async => _token = null;

  @override
  Future<String?> read() async => _token;

  @override
  Future<void> write(String token) async => _token = token;
}

class _FakeApiClient extends ApiClient {
  _FakeApiClient(this._handler) : super(tokenProvider: () async => null);

  final Future<Response<dynamic>> Function(
    String path,
    String method,
    Object? data,
    bool form,
  ) _handler;

  @override
  Future<Response<dynamic>> request(
    String path, {
    String method = 'GET',
    Object? data,
    bool form = false,
  }) =>
      _handler(path, method, data, form);
}

void main() {
  test('AuthService.register posts to /auth/register then logs in', () async {
    final calls = <(String, String, Object?, bool)>[];
    final store = _MemoryTokenStore();
    final api = _FakeApiClient((path, method, data, form) async {
      calls.add((path, method, data, form));
      if (path == '/auth/register') {
        return Response(
          requestOptions: RequestOptions(path: path),
          statusCode: 201,
          data: {
            'id': 11,
            'name': 'Sara Ali',
            'email': 'sara@school.edu',
            'role': 'guardian',
          },
        );
      }
      if (path == '/auth/login') {
        return Response(
          requestOptions: RequestOptions(path: path),
          statusCode: 200,
          data: {
            'access_token': 'jwt-token-123',
            'user': {
              'id': 11,
              'name': 'Sara Ali',
              'email': 'sara@school.edu',
              'role': 'guardian',
            },
          },
        );
      }
      throw UnimplementedError(path);
    });

    final auth = AuthService(storage: store, api: api);
    final user = await auth.register(
      name: 'Sara Ali',
      email: 'sara@school.edu',
      password: 'Password123',
      role: 'guardian',
    );

    expect(user.role, 'guardian');
    expect(await store.read(), 'jwt-token-123');
    expect(calls.length, 2);
    expect(calls[0].$1, '/auth/register');
    expect(calls[0].$2, 'POST');
    expect(calls[0].$3, {
      'name': 'Sara Ali',
      'email': 'sara@school.edu',
      'password': 'Password123',
      'role': 'guardian',
    });
    expect(calls[1].$1, '/auth/login');
    expect(calls[1].$4, isTrue);
  });

  test('AuthService.register surfaces server failure without faking success',
      () async {
    final store = _MemoryTokenStore();
    final api = _FakeApiClient((path, method, data, form) async {
      throw ApiFailure('Email already registered', statusCode: 400);
    });
    final auth = AuthService(storage: store, api: api);

    await expectLater(
      auth.register(
        name: 'Sara Ali',
        email: 'sara@school.edu',
        password: 'Password123',
        role: 'passenger',
      ),
      throwsA(
        isA<ApiFailure>().having(
          (e) => e.message,
          'message',
          'Email already registered',
        ),
      ),
    );
    expect(auth.user, isNull);
    expect(await store.read(), isNull);
  });

  testWidgets('Signup validation, role selection, navigation, and real error',
      (tester) async {
    final store = _MemoryTokenStore();
    final api = _FakeApiClient((path, method, data, form) async {
      throw ApiFailure('Email already registered', statusCode: 400);
    });
    final auth = AuthService(storage: store, api: api);

    await tester.pumpWidget(
      MaterialApp(
        home: RoleEntryScreen(auth: auth),
        routes: {
          '/student': (_) => const RoleHomeScreen(role: UserRole.student),
          '/guardian': (_) => const RoleHomeScreen(role: UserRole.guardian),
          '/driver': (_) => const RoleHomeScreen(role: UserRole.driver),
        },
      ),
    );
    await tester.pumpAndSettle();

    // Navigate from welcome -> Create account
    await tester.tap(find.text('Create account'));
    await tester.pumpAndSettle();

    expect(find.text('Create Your Account'), findsOneWidget);
    expect(find.text('I am a'), findsOneWidget);

    // Select Guardian role
    await tester.tap(find.text('Guardian'));
    await tester.pumpAndSettle();

    // Submit empty form -> validation messages
    final submitBtn = find.widgetWithText(FilledButton, 'Create account');
    await tester.ensureVisible(submitBtn);
    await tester.pumpAndSettle();
    await tester.tap(submitBtn);
    await tester.pumpAndSettle();
    expect(find.text('Enter your full name'), findsOneWidget);

    // Fill valid fields
    await tester.enterText(
      find.byType(TextFormField).at(0),
      'Sara Ali',
    );
    await tester.enterText(
      find.byType(TextFormField).at(1),
      'sara@school.edu',
    );
    await tester.enterText(
      find.byType(TextFormField).at(2),
      'Password123',
    );
    await tester.enterText(
      find.byType(TextFormField).at(3),
      'Password123',
    );

    await tester.ensureVisible(submitBtn);
    await tester.pumpAndSettle();
    await tester.tap(submitBtn);
    await tester.pumpAndSettle();

    // Displays real error, does not navigate
    expect(find.text('Email already registered'), findsOneWidget);
    expect(find.text('Create Your Account'), findsOneWidget);

    // Switch from Signup -> Login
    final signInLink = find.text('Sign in').last;
    await tester.ensureVisible(signInLink);
    await tester.pumpAndSettle();
    await tester.tap(signInLink);
    await tester.pumpAndSettle();
    expect(find.text('Welcome Back'), findsOneWidget);
  });

  testWidgets('GoVanLogo renders official logo asset and fallback slot',
      (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Column(
            children: [
              GoVanLogo(size: GoVanLogoSize.large),
              GoVanLogo(
                size: GoVanLogoSize.medium,
                assetPath: null,
                showText: true,
              ),
            ],
          ),
        ),
      ),
    );
    expect(find.bySemanticsLabel('GoVan logo'), findsNWidgets(2));
    expect(
      find.image(const AssetImage('assets/images/govan_logo.jpg')),
      findsOneWidget,
    );
    expect(find.byIcon(Icons.route_rounded), findsOneWidget);
  });

  testWidgets('Dashboards render cleanly on compact Android width (320px)',
      (tester) async {
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    await tester.pumpWidget(
      const MaterialApp(
        home: RoleHomeScreen(role: UserRole.student),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Good morning, Ayesha'), findsOneWidget);
  });
}
