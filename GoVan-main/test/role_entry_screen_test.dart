import 'package:smarttransportcoordinationsystem/features/shared/role_home_screen.dart';
import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smarttransportcoordinationsystem/features/shared/api_auth.dart';
import 'package:smarttransportcoordinationsystem/features/shared/role_entry_screen.dart';

class _MemoryTokenStore implements TokenStore {
  @override
  Future<String?> read() async => null;
  @override
  Future<void> write(String token) async {}
  @override
  Future<void> clear() async {}
}

class _FakeApiClient extends ApiClient {
  _FakeApiClient(this.handler) : super(tokenProvider: () async => null);
  final Future<Response<dynamic>> Function(String, String, Object?, bool)
  handler;
  @override
  Future<Response<dynamic>> request(
    String path, {
    String method = 'GET',
    Object? data,
    bool form = false,
  }) => handler(path, method, data, form);
}

AuthService _auth(
  Future<Response<dynamic>> Function(String, String, Object?, bool) handler,
) => AuthService(storage: _MemoryTokenStore(), api: _FakeApiClient(handler));

Response<dynamic> _response(String path, dynamic data) => Response(
  requestOptions: RequestOptions(path: path),
  data: data,
);

Widget app(AuthService auth) => MaterialApp(home: RoleEntryScreen(auth: auth));

void main() {
  test('dashboard greetings follow local time and current profile', () {
    expect(
      dashboardGreeting('  Amina   Ali', DateTime(2026, 1, 1, 11)),
      'Good morning, Amina',
    );
    expect(
      dashboardGreeting('Bilal\tKhan', DateTime(2026, 1, 1, 12)),
      'Good afternoon, Bilal',
    );
    expect(dashboardGreeting('   ', DateTime(2026, 1, 1, 17)), 'Good evening');
    expect(dashboardGreeting(null, DateTime(2026, 1, 1)), 'Good morning');
  });

  testWidgets('welcome screen navigates to the current sign-in form', (
    tester,
  ) async {
    await tester.pumpWidget(
      app(
        _auth(
          (path, method, data, form) async => throw ApiFailure('Unavailable'),
        ),
      ),
    );
    expect(find.textContaining('Move through your day'), findsOneWidget);
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Welcome back.'), findsOneWidget);
    expect(find.text('Log in'), findsOneWidget);
    expect(find.text('Enter Demo Mode'), findsNothing);
  });

  testWidgets(
    'signup presents organization member roles and approval request',
    (tester) async {
      final auth = _auth((path, method, data, form) async {
        if (path == '/auth/organization-options') {
          return _response(path, [
            {'id': 7, 'name': 'North School'},
          ]);
        }
        throw ApiFailure('Unavailable');
      });
      await tester.pumpWidget(app(auth));
      await tester.ensureVisible(find.text('Create account'));
      await tester.tap(find.text('Create account'));
      await tester.pumpAndSettle();
      expect(find.text('Student'), findsOneWidget);
      expect(find.text('Parent / Guardian'), findsOneWidget);
      expect(find.text('Organization'), findsNothing);
      await tester.tap(find.text('Student'));
      await tester.pumpAndSettle();
      expect(find.text('Guardian'), findsOneWidget);
      expect(find.text('Driver'), findsOneWidget);
      expect(find.text('Request to join organization'), findsOneWidget);
      expect(find.text('Open demo workspace'), findsNothing);
    },
  );

  testWidgets('pending member login displays the backend approval response', (
    tester,
  ) async {
    final auth = _auth(
      (path, method, data, form) async => throw ApiFailure(
        'Your signup request is awaiting organization admin approval.',
        statusCode: 403,
      ),
    );
    await tester.pumpWidget(app(auth));
    await tester.tap(find.text('Sign in'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byType(TextFormField).at(0),
      'member@school.edu',
    );
    await tester.enterText(find.byType(TextFormField).at(1), 'Password123');
    await tester.tap(find.text('Log in'));
    await tester.pumpAndSettle();
    expect(
      find.text('Your signup request is awaiting organization admin approval.'),
      findsOneWidget,
    );
    expect(find.text('Welcome back.'), findsOneWidget);
  });
}
