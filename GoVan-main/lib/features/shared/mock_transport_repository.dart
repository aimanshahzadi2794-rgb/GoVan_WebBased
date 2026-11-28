import 'dart:math' as math;

import 'models.dart';

String _dateKey(DateTime value) =>
    '${value.year.toString().padLeft(4, '0')}-${value.month.toString().padLeft(2, '0')}-${value.day.toString().padLeft(2, '0')}';

/// In-memory demo repository. Replace this boundary with an API repository in
/// the later integration phase; nothing here contacts a server.
class MockTransportRepository {
  static final MockTransportRepository instance = MockTransportRepository._();
  MockTransportRepository._();

  final children = <DemoChild>[
    const DemoChild(
      id: 'stu-01',
      name: 'Ayesha Khan',
      school: 'Crescent Model School',
      grade: 'Grade 6',
      route: 'Canal View • School Loop',
      pickup: 'Canal View Gate',
      dropoff: 'Crescent Main Gate',
      status: 'On time',
    ),
    const DemoChild(
      id: 'stu-02',
      name: 'Hamza Khan',
      school: 'Crescent Model School',
      grade: 'Grade 3',
      route: 'Canal View • School Loop',
      pickup: 'Canal View Gate',
      dropoff: 'Crescent Main Gate',
      status: 'On time',
    ),
  ];
  final routes = <DemoRoute>[
    const DemoRoute(
      id: 'r-01',
      name: 'Canal View • School Loop',
      from: 'Canal View',
      to: 'Crescent Model School',
      departure: '7:20 AM',
      arrival: '7:55 AM',
      stops: [
        'Canal View Gate',
        'Jinnah Avenue',
        'Park View',
        'Crescent Main Gate',
      ],
      seats: 4,
    ),
    const DemoRoute(
      id: 'r-02',
      name: 'Model Town • Campus Express',
      from: 'Model Town',
      to: 'City Campus',
      departure: '7:40 AM',
      arrival: '8:10 AM',
      stops: ['Model Town Link Road', 'Kalma Chowk', 'City Campus'],
      seats: 7,
    ),
    const DemoRoute(
      id: 'r-03',
      name: 'Garden Town • University Route',
      from: 'Garden Town',
      to: 'Central University',
      departure: '8:00 AM',
      arrival: '8:35 AM',
      stops: ['Garden Town Market', 'Liberty', 'Central University'],
      seats: 2,
    ),
  ];
  final bookings = <DemoBooking>[
    DemoBooking(
      id: 'BK-2401',
      studentId: 'stu-01',
      route: 'Canal View • School Loop',
      serviceDate: _dateKey(DateTime.now()),
      pickup: 'Canal View Gate',
      dropoff: 'Crescent Main Gate',
      status: BookingStatus.confirmed,
    ),
    DemoBooking(
      id: 'BK-2402',
      studentId: 'stu-02',
      route: 'Canal View • School Loop',
      serviceDate: _dateKey(DateTime.now().add(const Duration(days: 1))),
      pickup: 'Canal View Gate',
      dropoff: 'Crescent Main Gate',
    ),
    DemoBooking(
      id: 'BK-2388',
      studentId: 'stu-01',
      route: 'Model Town • Campus Express',
      serviceDate: 'Nov 20',
      pickup: 'Model Town Link Road',
      dropoff: 'City Campus',
      status: BookingStatus.rejected,
      rejectionReason:
          'This route does not serve your selected school on that date.',
    ),
  ];
  final trips = <DemoTrip>[
    DemoTrip(
      id: 'T-510',
      route: 'Canal View • School Loop',
      time: '7:20 AM',
      vehicle: 'Toyota Hiace',
      plate: 'LEB 4821',
      driver: 'Usman Ali',
      stops: [
        'Canal View Gate',
        'Jinnah Avenue',
        'Park View',
        'Crescent Main Gate',
      ],
      eta: '7:55 AM',
      passengers: [
        DemoPassenger(
          name: 'Ayesha Khan',
          pickup: 'Canal View Gate',
          dropoff: 'Crescent Main Gate',
        ),
        DemoPassenger(
          name: 'Hamza Khan',
          pickup: 'Canal View Gate',
          dropoff: 'Crescent Main Gate',
        ),
        DemoPassenger(
          name: 'Zain Ahmed',
          pickup: 'Jinnah Avenue',
          dropoff: 'Crescent Main Gate',
        ),
      ],
    ),
    DemoTrip(
      id: 'T-511',
      route: 'Model Town • Campus Express',
      time: '7:40 AM',
      vehicle: 'Suzuki APV',
      plate: 'LEB 7380',
      driver: 'Bilal Raza',
      stops: ['Model Town Link Road', 'Kalma Chowk', 'City Campus'],
      eta: '8:10 AM',
      passengers: [
        DemoPassenger(
          name: 'Mariam Shah',
          pickup: 'Model Town Link Road',
          dropoff: 'City Campus',
        ),
      ],
    ),
  ];
  final notifications = <DemoNotification>[
    DemoNotification(
      id: 'N-2401',
      title: 'Trip update',
      message: 'Ayesha’s trip is on time. The van is near Park View.',
      isRead: true,
    ),
    DemoNotification(
      id: 'N-2402',
      title: 'Booking update',
      message: 'Your booking request BK-2402 is waiting for fleet approval.',
    ),
    DemoNotification(
      id: 'N-2388',
      title: 'Trip update',
      message: 'Trip completed yesterday at 3:42 PM.',
      isRead: true,
    ),
  ];
  final alerts = <DemoAlert>[];
  final incidents = <String>[];
  final driverProfile = DemoDriverProfile(name: 'Usman Ali');
  final activity = <String>[
    'Pickup confirmed • Ayesha • 7:31 AM',
    'Drop-off confirmed • Ayesha • Yesterday, 3:46 PM',
  ];

  String dateKey(DateTime value) => _dateKey(value);

  int availableSeats(DemoRoute route, String serviceDate) {
    final confirmed = bookings
        .where(
          (booking) =>
              booking.route == route.name &&
              booking.serviceDate == serviceDate &&
              booking.status == BookingStatus.confirmed,
        )
        .length;
    return math.max(0, route.seats - confirmed);
  }

  int get unreadNotificationCount =>
      notifications.where((notification) => !notification.isRead).length;

  void _addNotification(String title, String message) {
    notifications.insert(
      0,
      DemoNotification(
        id: 'N-${DateTime.now().microsecondsSinceEpoch}',
        title: title,
        message: message,
      ),
    );
  }

  void markNotificationRead(DemoNotification notification) {
    notification.isRead = true;
  }

  DemoBooking request({
    required String studentId,
    required DemoRoute route,
    required String date,
    required String pickup,
    required String dropoff,
  }) {
    if (availableSeats(route, date) == 0) {
      throw StateError('This route is full for the selected service date.');
    }
    final alreadyConfirmed = bookings.any(
      (booking) =>
          booking.studentId == studentId &&
          booking.route == route.name &&
          booking.status == BookingStatus.confirmed,
    );
    if (alreadyConfirmed) {
      throw StateError(
        'This student already has a confirmed booking on this route.',
      );
    }
    final booking = DemoBooking(
      id: 'BK-${DateTime.now().millisecondsSinceEpoch % 100000}',
      studentId: studentId,
      route: route.name,
      serviceDate: date,
      pickup: pickup,
      dropoff: dropoff,
    );
    bookings.insert(0, booking);
    _addNotification(
      'Booking submitted',
      'Booking ${booking.id} submitted for fleet review. Status: Pending.',
    );
    return booking;
  }

  void cancel(DemoBooking booking) {
    if (booking.status != BookingStatus.pending &&
        booking.status != BookingStatus.confirmed) {
      return;
    }
    booking.status = BookingStatus.cancelled;
    _addNotification(
      'Booking cancelled',
      'Booking ${booking.id} was cancelled.',
    );
  }

  void recordAttendance(DemoPassenger passenger, String status) {
    passenger.attendance = status;
    activity.insert(
      0,
      '$status • ${passenger.name} • ${DateTime.now().toLocal().hour}:${DateTime.now().toLocal().minute.toString().padLeft(2, '0')}',
    );
  }

  bool canStartTrip(DemoTrip trip) =>
      trip.status == 'scheduled' &&
      !trips.any((other) => other.id != trip.id && other.status == 'active');

  bool startTrip(DemoTrip trip) {
    if (!canStartTrip(trip)) return false;
    trip.status = 'active';
    activity.insert(0, 'Trip started • ${trip.route} • ${trip.time}');
    _addNotification('Trip started', '${trip.route} is now on route.');
    return true;
  }

  void advanceTrip(DemoTrip trip) {
    if (trip.status != 'active' || trip.progress >= trip.stops.length) return;
    final reached = trip.stops[trip.progress];
    trip.progress++;
    activity.insert(0, 'Stop reached • $reached • ${trip.route}');
    _addNotification('Stop reached', '${trip.route}: $reached.');
  }

  void completeTrip(DemoTrip trip) {
    if (trip.status != 'active') return;
    trip.status = 'completed';
    trip.progress = trip.stops.length;
    activity.insert(0, 'Trip completed • ${trip.route} • ${trip.time}');
    _addNotification('Trip completed', '${trip.route} has finished.');
  }

  DemoAlert raiseSos({String? tripId, String? location}) {
    final alert = DemoAlert(
      id: 'A-${DateTime.now().microsecondsSinceEpoch}',
      message: tripId == null
          ? 'Local demo SOS raised without an assigned active trip.'
          : 'Local demo SOS raised for trip $tripId.',
      location: location,
    );
    alerts.insert(0, alert);
    _addNotification('Demo SOS recorded', alert.message);
    activity.insert(0, 'SOS raised • ${alert.createdAt.toLocal()}');
    return alert;
  }

  void addIncident(String description) {
    incidents.insert(0, description);
    activity.insert(0, 'Incident note saved • $description');
    _addNotification('Incident note saved', description);
  }

  void saveDriverProfile({
    required String phone,
    required String licenseNumber,
    required String licenseExpiry,
  }) {
    driverProfile.phone = phone;
    driverProfile.licenseNumber = licenseNumber;
    driverProfile.licenseExpiry = licenseExpiry;
    activity.insert(0, 'Driver profile updated • ${driverProfile.name}');
  }
}
