import 'package:flutter_test/flutter_test.dart';
import 'package:smarttransportcoordinationsystem/features/shared/mock_transport_repository.dart';
import 'package:smarttransportcoordinationsystem/features/shared/models.dart';

void main() {
  late MockTransportRepository repo;

  setUp(() {
    repo = MockTransportRepository.instance;
    const seedBookingIds = {'BK-2401', 'BK-2402', 'BK-2388'};
    repo.bookings.removeWhere(
      (booking) => !seedBookingIds.contains(booking.id),
    );
    repo.bookings.firstWhere((booking) => booking.id == 'BK-2401').status =
        BookingStatus.confirmed;
    repo.bookings.firstWhere((booking) => booking.id == 'BK-2402').status =
        BookingStatus.pending;
    repo.bookings.firstWhere((booking) => booking.id == 'BK-2388').status =
        BookingStatus.rejected;
    const seedNotificationIds = {'N-2401', 'N-2402', 'N-2388'};
    repo.notifications.removeWhere(
      (notification) => !seedNotificationIds.contains(notification.id),
    );
    repo.notifications.firstWhere((item) => item.id == 'N-2401').isRead = true;
    repo.notifications.firstWhere((item) => item.id == 'N-2402').isRead = false;
    repo.notifications.firstWhere((item) => item.id == 'N-2388').isRead = true;
    repo.alerts.clear();
    repo.incidents.clear();
    repo.activity
      ..clear()
      ..addAll([
        'Pickup confirmed • Ayesha • 7:31 AM',
        'Drop-off confirmed • Ayesha • Yesterday, 3:46 PM',
      ]);
    repo.driverProfile
      ..phone = ''
      ..licenseNumber = ''
      ..licenseExpiry = '';
    for (final trip in repo.trips) {
      trip.status = 'scheduled';
      trip.progress = 0;
      for (final passenger in trip.passengers) {
        passenger.attendance = 'Waiting';
      }
    }
  });

  test('new booking requests stay pending and create a notification', () {
    final booking = repo.request(
      studentId: 'stu-new',
      route: repo.routes.first,
      date: '2026-12-01',
      pickup: repo.routes.first.stops.first,
      dropoff: repo.routes.first.stops.last,
    );

    expect(booking.status, BookingStatus.pending);
    expect(repo.bookings.first, same(booking));
    expect(repo.notifications.first.message, contains(booking.id));
    expect(repo.notifications.first.message, contains('Pending'));
  });

  test('pending and confirmed bookings can be cancelled, rejected cannot', () {
    final pending = repo.request(
      studentId: 'stu-new',
      route: repo.routes.first,
      date: '2026-12-02',
      pickup: repo.routes.first.stops.first,
      dropoff: repo.routes.first.stops.last,
    );
    final confirmed = repo.bookings.firstWhere(
      (booking) => booking.status == BookingStatus.confirmed,
    );
    final rejected = repo.bookings.firstWhere(
      (booking) => booking.status == BookingStatus.rejected,
    );

    repo.cancel(pending);
    repo.cancel(confirmed);
    repo.cancel(rejected);

    expect(pending.status, BookingStatus.cancelled);
    expect(confirmed.status, BookingStatus.cancelled);
    expect(rejected.status, BookingStatus.rejected);
  });

  test(
    'capacity counts confirmed bookings only for the selected service date',
    () {
      final route = repo.routes.first;
      final serviceDate = repo.dateKey(
        DateTime.now().add(const Duration(days: 4)),
      );

      for (final status in [
        BookingStatus.pending,
        BookingStatus.rejected,
        BookingStatus.cancelled,
      ]) {
        repo.bookings.add(
          DemoBooking(
            id: 'test-$status',
            studentId: 'stu-test',
            route: route.name,
            serviceDate: serviceDate,
            pickup: route.stops.first,
            dropoff: route.stops.last,
            status: status,
          ),
        );
      }
      expect(repo.availableSeats(route, serviceDate), route.seats);

      for (var i = 0; i < route.seats; i++) {
        repo.bookings.add(
          DemoBooking(
            id: 'test-confirmed-$i',
            studentId: 'stu-confirmed-$i',
            route: route.name,
            serviceDate: serviceDate,
            pickup: route.stops.first,
            dropoff: route.stops.last,
            status: BookingStatus.confirmed,
          ),
        );
      }

      expect(repo.availableSeats(route, serviceDate), 0);
      expect(
        () => repo.request(
          studentId: 'stu-new',
          route: route,
          date: serviceDate,
          pickup: route.stops.first,
          dropoff: route.stops.last,
        ),
        throwsA(isA<StateError>()),
      );
    },
  );

  test(
    'driver trips cannot overlap and route progress follows actual stops',
    () {
      final first = repo.trips.first;
      final second = repo.trips.last;

      expect(repo.startTrip(first), isTrue);
      expect(repo.canStartTrip(second), isFalse);
      expect(repo.startTrip(second), isFalse);
      for (var i = 0; i < first.stops.length; i++) {
        repo.advanceTrip(first);
      }
      expect(first.progress, first.stops.length);
      expect(first.nextStop, isNull);
      repo.completeTrip(first);
      expect(repo.canStartTrip(second), isTrue);
      expect(repo.startTrip(second), isTrue);
    },
  );

  test('a student cannot submit another request on a confirmed route', () {
    final route = repo.routes.first;

    expect(
      () => repo.request(
        studentId: 'stu-01',
        route: route,
        date: repo.dateKey(DateTime.now().add(const Duration(days: 1))),
        pickup: route.stops.first,
        dropoff: route.stops.last,
      ),
      throwsA(isA<StateError>()),
    );
  });

  test('notifications can be marked read and demo SOS is recorded locally', () {
    final notification = repo.notifications.firstWhere((item) => !item.isRead);
    repo.markNotificationRead(notification);
    final alert = repo.raiseSos(
      tripId: repo.trips.first.id,
      location: '31.5204, 74.3587',
    );

    expect(notification.isRead, isTrue);
    expect(repo.alerts.first, same(alert));
    expect(alert.message, contains(repo.trips.first.id));
    expect(alert.location, '31.5204, 74.3587');
  });

  test('driver trip actions and attendance update local state', () {
    final trip = repo.trips.first;
    final passenger = trip.passengers.first;

    repo.startTrip(trip);
    repo.advanceTrip(trip);
    repo.recordAttendance(passenger, 'Picked up');

    expect(trip.status, 'active');
    expect(trip.progress, 1);
    expect(passenger.attendance, 'Picked up');
    expect(repo.activity.first, contains('Picked up'));

    repo.completeTrip(trip);
    expect(trip.status, 'completed');
    expect(trip.progress, 4);
  });
}
