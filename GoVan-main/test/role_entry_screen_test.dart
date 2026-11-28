import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smarttransportcoordinationsystem/features/shared/models.dart';
import 'package:smarttransportcoordinationsystem/features/shared/role_entry_screen.dart';
import 'package:smarttransportcoordinationsystem/features/shared/role_home_screen.dart';

Widget app() => MaterialApp(home: const RoleEntryScreen(), routes: {
  '/student': (_) => const RoleHomeScreen(role: UserRole.student),
  '/guardian': (_) => const RoleHomeScreen(role: UserRole.guardian),
  '/driver': (_) => const RoleHomeScreen(role: UserRole.driver),
});

Future<void> enterDemo(WidgetTester tester, String role) async {
  await tester.tap(find.text('Enter Demo Mode'));
  // Demo mode changes the same entry screen's state; wait for its conditional
  // role list to be built before creating a finder for the selected option.
  await tester.pump();
  await tester.pumpAndSettle();
  expect(find.text('CONTINUE AS'), findsOneWidget);
  final roleFinder = find.text(role, skipOffstage: false);
  expect(roleFinder, findsOneWidget, reason: 'Expected visible demo role option "$role" after opening Demo Mode.');
  await tester.ensureVisible(roleFinder);
  await tester.pumpAndSettle();
  await tester.tap(roleFinder);
  await tester.pumpAndSettle();
  final openFinder = find.text('Open demo workspace');
  await tester.ensureVisible(openFinder);
  await tester.pumpAndSettle();
  await tester.tap(openFinder);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Student demo selection opens the existing student workspace', (tester) async {
    await tester.pumpWidget(app());
    expect(find.textContaining('Move through your day'), findsOneWidget);
    await enterDemo(tester, 'Student / Passenger');
    expect(find.text('Good morning, Ayesha'), findsOneWidget);
    expect(find.text('DEMO DATA · Not live vehicle or service information'), findsOneWidget);
  });

  testWidgets('Guardian demo opens linked children and family tools', (tester) async {
    await tester.pumpWidget(app());
    await enterDemo(tester, 'Parent / Guardian');
    expect(find.text('Family overview'), findsOneWidget);
    expect(find.text('Linked students'), findsOneWidget);
    expect(find.text('Pending requests'), findsOneWidget);
    final childrenNav = find.text('Children').first;
    await tester.ensureVisible(childrenNav);
    await tester.tap(childrenNav);
    await tester.pumpAndSettle();
    expect(find.text('Linked students'), findsWidgets);
    final moreNav = find.text('More').first;
    await tester.ensureVisible(moreNav);
    await tester.tap(moreNav);
    await tester.pumpAndSettle();
    expect(find.text('Family tools'), findsOneWidget);
    expect(find.text('Emergency support'), findsOneWidget);
    expect(find.text('Contact support'), findsOneWidget);
  });

  testWidgets('Driver demo opens assigned trip and attendance', (tester) async {
    await tester.pumpWidget(app());
    await enterDemo(tester, 'Driver');
    expect(find.text('Your assigned trips for today.'), findsOneWidget);
    final attendance = find.text('Attendance').first;
    await tester.ensureVisible(attendance);
    await tester.tap(attendance);
    await tester.pumpAndSettle();
    expect(find.text('Passenger attendance'), findsOneWidget);
    expect(find.text('Picked up'), findsWidgets);
  });
}
