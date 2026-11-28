enum UserRole { student, guardian, driver }

enum BookingStatus { pending, confirmed, rejected, cancelled, completed }

class DemoChild {
  const DemoChild({
    required this.id,
    required this.name,
    required this.school,
    required this.grade,
    required this.route,
    required this.pickup,
    required this.dropoff,
    required this.status,
  });
  final String id, name, school, grade, route, pickup, dropoff, status;
}

class DemoRoute {
  const DemoRoute({
    required this.id,
    required this.name,
    required this.from,
    required this.to,
    required this.departure,
    required this.arrival,
    required this.stops,
    required this.seats,
  });
  final String id, name, from, to, departure, arrival;
  final List<String> stops;
  final int seats;
}

class DemoBooking {
  DemoBooking({
    required this.id,
    required this.studentId,
    required this.route,
    required this.serviceDate,
    required this.pickup,
    required this.dropoff,
    this.status = BookingStatus.pending,
    this.rejectionReason,
  });
  final String id, studentId, route, serviceDate, pickup, dropoff;
  BookingStatus status;
  String? rejectionReason;
}

class DemoTrip {
  DemoTrip({
    required this.id,
    required this.route,
    required this.time,
    required this.vehicle,
    required this.plate,
    required this.driver,
    required this.passengers,
    required this.stops,
    required this.eta,
    this.status = 'scheduled',
    this.progress = 0,
  });
  final String id, route, time, vehicle, plate, driver;
  final List<DemoPassenger> passengers;
  final List<String> stops;
  final String eta;
  String status;
  int progress;
  String? get nextStop => progress < stops.length ? stops[progress] : null;
}

class DemoPassenger {
  DemoPassenger({
    required this.name,
    required this.pickup,
    required this.dropoff,
    this.attendance = 'Waiting',
  });
  final String name, pickup, dropoff;
  String attendance;
}

class DemoNotification {
  DemoNotification({
    required this.id,
    required this.title,
    required this.message,
    DateTime? createdAt,
    this.isRead = false,
  }) : createdAt = createdAt ?? DateTime.now();

  final String id;
  final String title;
  final String message;
  final DateTime createdAt;
  bool isRead;
}

class DemoAlert {
  DemoAlert({
    required this.id,
    required this.message,
    this.location,
    DateTime? createdAt,
  }) : createdAt = createdAt ?? DateTime.now();

  final String id;
  final String message;
  final String? location;
  final DateTime createdAt;
}

class DemoDriverProfile {
  DemoDriverProfile({
    required this.name,
    this.phone = '',
    this.licenseNumber = '',
    this.licenseExpiry = '',
  });

  final String name;
  String phone;
  String licenseNumber;
  String licenseExpiry;
}
