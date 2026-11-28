import 'dart:async';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'design_system.dart';
import 'mock_transport_repository.dart';
import 'models.dart';
import 'api_auth.dart';

class RoleHomeScreen extends StatefulWidget {
  const RoleHomeScreen({super.key, required this.role});
  final UserRole role;
  @override
  State<RoleHomeScreen> createState() => _RoleHomeScreenState();
}

class _RoleHomeScreenState extends State<RoleHomeScreen> {
  final repo = MockTransportRepository.instance;
  int index = 0;
  String childId = 'stu-01';
  late String _driverPhone;
  late String _driverLicenseNumber;
  late String _driverLicenseExpiry;
  StreamSubscription<Position>? _positionSubscription;
  Position? _lastPosition;
  String _locationStatus = 'Location not shared on this device.';

  @override
  void initState() {
    super.initState();
    _driverPhone = repo.driverProfile.phone;
    _driverLicenseNumber = repo.driverProfile.licenseNumber;
    _driverLicenseExpiry = repo.driverProfile.licenseExpiry;
  }

  @override
  void dispose() {
    unawaited(_positionSubscription?.cancel());
    super.dispose();
  }

  String get roleName => switch (widget.role) {
    UserRole.student => 'Student',
    UserRole.guardian => 'Guardian',
    UserRole.driver => 'Driver',
  };
  List<(String, IconData)> get nav => switch (widget.role) {
    UserRole.student => [
      ('Home', Icons.home_rounded),
      ('Book', Icons.add_road_rounded),
      ('Track', Icons.map_outlined),
      ('Updates', Icons.notifications_none_rounded),
      ('Profile', Icons.person_outline_rounded),
    ],
    UserRole.guardian => [
      ('Home', Icons.home_rounded),
      ('Children', Icons.family_restroom_rounded),
      ('Bookings', Icons.event_note_rounded),
      ('Activity', Icons.history_rounded),
      ('More', Icons.grid_view_rounded),
    ],
    UserRole.driver => [
      ('Today', Icons.today_rounded),
      ('Attendance', Icons.fact_check_outlined),
      ('Route', Icons.route_rounded),
      ('Safety', Icons.sos_rounded),
      ('Profile', Icons.person_outline_rounded),
    ],
  };
  DemoChild get selectedChild =>
      repo.children.firstWhere((c) => c.id == childId);
  DemoTrip get activeTrip => repo.trips.firstWhere(
    (t) => t.status == 'active',
    orElse: () => repo.trips.firstWhere(
      (t) => t.status == 'scheduled',
      orElse: () => repo.trips.first,
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Row(
        children: [
          Container(
            width: 30,
            height: 30,
            decoration: BoxDecoration(
              color: GoVanColors.navy,
              borderRadius: BorderRadius.circular(9),
            ),
            child: const Icon(
              Icons.route_rounded,
              color: Colors.white,
              size: 18,
            ),
          ),
          const SizedBox(width: 9),
          const Text('GoVan', style: TextStyle(fontWeight: FontWeight.w800)),
        ],
      ),
      actions: [
        IconButton(
          tooltip: 'Notifications',
          onPressed: _showNotifications,
          icon: Badge(
            isLabelVisible: repo.unreadNotificationCount > 0,
            label: Text('${repo.unreadNotificationCount}'),
            child: const Icon(Icons.notifications_none_rounded),
          ),
        ),
        const SizedBox(width: 8),
      ],
    ),
    body: SafeArea(
      child: Column(
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 4, 16, 10),
            child: DemoBanner(),
          ),
          Expanded(
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 180),
              child: _page(key: ValueKey('$roleName-$index')),
            ),
          ),
        ],
      ),
    ),
    bottomNavigationBar: NavigationBar(
      selectedIndex: index,
      onDestinationSelected: (value) => setState(() => index = value),
      destinations: [
        for (final item in nav)
          NavigationDestination(icon: Icon(item.$2), label: item.$1),
      ],
    ),
  );

  Widget _page({required Key key}) {
    if (widget.role == UserRole.student) {
      return switch (index) {
        0 => _studentHome(key),
        1 => _bookingPage(key, guardian: false),
        2 => _trackPage(key, guardian: false),
        3 => _notifications(key),
        _ => _profile(key),
      };
    }
    if (widget.role == UserRole.guardian) {
      return switch (index) {
        0 => _guardianHome(key),
        1 => _childrenPage(key),
        2 => _bookingPage(key, guardian: true),
        3 => _activityPage(key),
        _ => _morePage(key),
      };
    }
    return switch (index) {
      0 => _driverHome(key),
      1 => _attendancePage(key),
      2 => _driverRoutePage(key),
      3 => _safetyPage(key),
      _ => _driverProfile(key),
    };
  }

  Widget _scroll(Key key, List<Widget> children) => ListView(
    key: key,
    padding: const EdgeInsets.fromLTRB(18, 10, 18, 28),
    children: children,
  );
  Widget _studentHome(Key key) => _scroll(key, [
    Text(
      'Good morning, Ayesha',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 4),
    const Text(
      'Your school ride at a glance.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 18),
    _tripCard(activeTrip),
    const SizedBox(height: 12),
    FilledButton.tonalIcon(
      onPressed: _showSos,
      icon: const Icon(Icons.sos_rounded),
      label: const Text('Emergency assistance'),
    ),
    const SizedBox(height: 17),
    const SectionTitle('Quick actions'),
    const SizedBox(height: 10),
    Row(
      children: [
        _quick(
          'Request a ride',
          Icons.add_road_rounded,
          () => setState(() => index = 1),
        ),
        const SizedBox(width: 10),
        _quick(
          'Trip updates',
          Icons.notifications_none_rounded,
          () => setState(() => index = 3),
        ),
      ],
    ),
    const SizedBox(height: 18),
    const SectionTitle('Next school trip'),
    const SizedBox(height: 10),
    _detailCard(
      'Canal View • School Loop',
      'Pickup 7:20 AM  ·  Canal View Gate',
      'Drop-off Crescent Main Gate',
      Icons.route_rounded,
    ),
  ]);
  Widget _guardianHome(Key key) => _scroll(key, [
    Text('Family overview', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 5),
    const Text(
      'A simple view of the school day.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 16),
    _childSelector(),
    const SizedBox(height: 13),
    _tripCard(activeTrip, child: selectedChild.name),
    const SizedBox(height: 16),
    Row(
      children: [
        Expanded(
          child: _metric(
            'Linked students',
            '${repo.children.length}',
            Icons.family_restroom_rounded,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: _metric(
            'Pending requests',
            '${repo.bookings.where((b) => b.status == BookingStatus.pending).length}',
            Icons.schedule_rounded,
          ),
        ),
      ],
    ),
    const SizedBox(height: 17),
    const SectionTitle('Pickup and drop-off'),
    const SizedBox(height: 9),
    _detailCard(
      selectedChild.route,
      'Pickup · ${selectedChild.pickup}',
      'Drop-off · ${selectedChild.dropoff}',
      Icons.place_outlined,
    ),
    const SizedBox(height: 17),
    OutlinedButton.icon(
      onPressed: () => setState(() => index = 2),
      icon: const Icon(Icons.add_rounded),
      label: const Text('Request transport for a child'),
    ),
    const SizedBox(height: 8),
    FilledButton.tonalIcon(
      onPressed: _showGuardianTracking,
      icon: const Icon(Icons.location_on_outlined),
      label: const Text('Track selected child'),
    ),
  ]);
  Widget _childSelector() => SurfaceCard(
    child: DropdownButtonFormField<String>(
      initialValue: childId,
      decoration: const InputDecoration(
        labelText: 'Selected student',
        prefixIcon: Icon(Icons.person_outline),
        contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 9),
      ),
      items: [
        for (final c in repo.children)
          DropdownMenuItem(value: c.id, child: Text('${c.name} · ${c.grade}')),
      ],
      onChanged: (v) => setState(() => childId = v ?? childId),
    ),
  );
  Widget _tripCard(DemoTrip trip, {String? child}) => SurfaceCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Icon(
              Icons.directions_bus_filled_rounded,
              color: GoVanColors.teal,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                trip.route,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            StatusTag(
              trip.status == 'active' ? 'On route' : 'Scheduled',
              tone: trip.status == 'active'
                  ? GoVanColors.teal
                  : GoVanColors.blue,
            ),
          ],
        ),
        const SizedBox(height: 15),
        Row(
          children: [
            Expanded(
              child: _miniInfo(
                'PICKUP',
                child == null ? '7:20 AM' : '7:20 AM · ${selectedChild.pickup}',
              ),
            ),
            Expanded(child: _miniInfo('ETA', trip.eta)),
          ],
        ),
        const Divider(height: 24),
        Row(
          children: [
            const Icon(
              Icons.near_me_outlined,
              color: GoVanColors.teal,
              size: 18,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                'Next stop · ${trip.nextStop ?? 'Route complete'}',
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            const Icon(
              Icons.directions_car_filled_outlined,
              color: GoVanColors.muted,
              size: 18,
            ),
            const SizedBox(width: 8),
            Text(
              '${trip.vehicle} · ${trip.plate}',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            const Spacer(),
            Text(
              trip.driver,
              style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
            ),
          ],
        ),
      ],
    ),
  );
  Widget _miniInfo(String label, String value) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        label,
        style: const TextStyle(
          fontSize: 10,
          color: GoVanColors.muted,
          fontWeight: FontWeight.w800,
          letterSpacing: .7,
        ),
      ),
      const SizedBox(height: 4),
      Text(
        value,
        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
      ),
    ],
  );
  Widget _metric(String title, String value, IconData icon) => SurfaceCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: GoVanColors.teal),
        const SizedBox(height: 10),
        Text(value, style: Theme.of(context).textTheme.headlineSmall),
        Text(
          title,
          style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
        ),
      ],
    ),
  );
  Widget _detailCard(
    String title,
    String line1,
    String line2,
    IconData icon,
  ) => SurfaceCard(
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: 42,
          height: 42,
          decoration: BoxDecoration(
            color: const Color(0xFFEAF4F5),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Icon(icon, color: GoVanColors.teal),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 6),
              Text(
                line1,
                style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
              Text(
                line2,
                style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
            ],
          ),
        ),
      ],
    ),
  );
  Widget _quick(String text, IconData icon, VoidCallback onTap) => Expanded(
    child: InkWell(
      onTap: onTap,
      child: SurfaceCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: GoVanColors.teal),
            const SizedBox(height: 12),
            Text(text, style: const TextStyle(fontWeight: FontWeight.w700)),
          ],
        ),
      ),
    ),
  );

  Widget _bookingPage(Key key, {required bool guardian}) => _scroll(key, [
    Text(
      guardian ? 'Bookings for your family' : 'Find a school ride',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 5),
    Text(
      guardian
          ? 'Choose a linked student and submit a request.'
          : 'Requests stay pending until an authorized fleet manager reviews them.',
      style: const TextStyle(color: GoVanColors.muted),
    ),
    if (!guardian) ...[const SizedBox(height: 15), _routeList(guardian: false)],
    if (guardian) ...[
      const SizedBox(height: 14),
      _childSelector(),
      const SizedBox(height: 12),
      _routeList(guardian: true),
    ],
    const SizedBox(height: 21),
    SectionTitle(
      'Request history',
      trailing: Text(
        '${repo.bookings.length} total',
        style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
      ),
    ),
    const SizedBox(height: 10),
    ...repo.bookings
        .where((b) => !guardian || b.studentId == childId)
        .map(_bookingCard),
  ]);
  Widget _routeList({required bool guardian}) => Column(
    children: [
      for (final route in repo.routes)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: SurfaceCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        route.name,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                    ),
                    StatusTag(
                      '${repo.availableSeats(route, repo.dateKey(DateTime.now().add(const Duration(days: 1))))} left',
                      tone: GoVanColors.blue,
                    ),
                  ],
                ),
                const SizedBox(height: 7),
                Text(
                  '${route.from} → ${route.to}',
                  style: const TextStyle(
                    color: GoVanColors.muted,
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 10),
                Wrap(
                  spacing: 9,
                  children: [
                    Text(
                      'Pickup ${route.departure}',
                      style: const TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      'Drop-off ${route.arrival}',
                      style: const TextStyle(
                        fontSize: 12,
                        color: GoVanColors.muted,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Align(
                  alignment: Alignment.centerRight,
                  child: _hasConfirmedBooking(route, guardian: guardian)
                      ? const StatusTag('Already booked')
                      : TextButton.icon(
                          onPressed: () =>
                              _requestBooking(route, guardian: guardian),
                          icon: const Icon(Icons.add_circle_outline),
                          label: const Text('Request ride'),
                        ),
                ),
              ],
            ),
          ),
        ),
    ],
  );
  bool _hasConfirmedBooking(DemoRoute route, {required bool guardian}) =>
      repo.bookings.any(
        (booking) =>
            booking.studentId == (guardian ? childId : 'stu-01') &&
            booking.route == route.name &&
            booking.status == BookingStatus.confirmed,
      );
  Widget _bookingCard(DemoBooking booking) => Padding(
    padding: const EdgeInsets.only(bottom: 9),
    child: SurfaceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  booking.route,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              StatusTag(
                _statusLabel(booking.status),
                tone: _statusColor(booking.status),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            '${booking.serviceDate} · ${booking.pickup} → ${booking.dropoff}',
            style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
          ),
          if (booking.rejectionReason != null) ...[
            const SizedBox(height: 8),
            Text(
              booking.rejectionReason!,
              style: const TextStyle(color: GoVanColors.red, fontSize: 12),
            ),
          ],
          if (booking.status == BookingStatus.pending ||
              booking.status == BookingStatus.confirmed) ...[
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerRight,
              child: TextButton(
                onPressed: () => setState(() => repo.cancel(booking)),
                child: Text(
                  booking.status == BookingStatus.confirmed
                      ? 'Cancel booking'
                      : 'Cancel request',
                ),
              ),
            ),
          ],
        ],
      ),
    ),
  );
  String _statusLabel(BookingStatus s) => switch (s) {
    BookingStatus.pending => 'Pending',
    BookingStatus.confirmed => 'Confirmed',
    BookingStatus.rejected => 'Rejected',
    BookingStatus.cancelled => 'Cancelled',
    BookingStatus.completed => 'Completed',
  };
  Color _statusColor(BookingStatus s) => switch (s) {
    BookingStatus.pending => GoVanColors.amber,
    BookingStatus.confirmed => GoVanColors.teal,
    BookingStatus.rejected => GoVanColors.red,
    BookingStatus.cancelled => GoVanColors.muted,
    BookingStatus.completed => GoVanColors.blue,
  };
  Future<void> _requestBooking(
    DemoRoute route, {
    required bool guardian,
  }) async {
    String date = repo.dateKey(DateTime.now().add(const Duration(days: 1)));
    String pickup = route.stops.first;
    String dropoff = route.stops.last;
    final result = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheet) => Padding(
          padding: EdgeInsets.fromLTRB(
            20,
            20,
            20,
            20 + MediaQuery.viewInsetsOf(ctx).bottom,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Request a ride', style: Theme.of(ctx).textTheme.titleLarge),
              const SizedBox(height: 6),
              Text(
                'Local demo request for ${guardian ? selectedChild.name : 'Ayesha Khan'} · ${route.name}',
                style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
              const SizedBox(height: 17),
              TextFormField(
                key: ValueKey(date),
                initialValue: date,
                readOnly: true,
                decoration: const InputDecoration(
                  labelText: 'Service date',
                  prefixIcon: Icon(Icons.calendar_today_outlined),
                ),
                onTap: () async {
                  final picked = await showDatePicker(
                    context: ctx,
                    initialDate: DateTime.now().add(const Duration(days: 1)),
                    firstDate: DateTime.now(),
                    lastDate: DateTime.now().add(const Duration(days: 180)),
                  );
                  if (picked != null) {
                    setSheet(() => date = repo.dateKey(picked));
                  }
                },
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: pickup,
                decoration: const InputDecoration(labelText: 'Pickup stop'),
                items: [
                  for (final s in route.stops)
                    DropdownMenuItem(value: s, child: Text(s)),
                ],
                onChanged: (v) => setSheet(() => pickup = v ?? pickup),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: dropoff,
                decoration: const InputDecoration(labelText: 'Drop-off stop'),
                items: [
                  for (final s in route.stops.skip(
                    route.stops.indexOf(pickup) + 1,
                  ))
                    DropdownMenuItem(value: s, child: Text(s)),
                ],
                onChanged: (v) => setSheet(() => dropoff = v ?? dropoff),
              ),
              const SizedBox(height: 18),
              Text(
                'Seats available for $date: ${repo.availableSeats(route, date)}',
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 10),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: repo.availableSeats(route, date) == 0
                      ? null
                      : () => Navigator.pop(ctx, true),
                  child: Text(
                    repo.availableSeats(route, date) == 0
                        ? 'Route full for this date'
                        : 'Submit request · pending review',
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (result == true && mounted) {
      try {
        setState(
          () => repo.request(
            studentId: guardian ? childId : 'stu-01',
            route: route,
            date: date,
            pickup: pickup,
            dropoff: dropoff,
          ),
        );
        showDemoMessage(
          context,
          'Request submitted locally as Pending. No service was contacted.',
        );
      } on StateError catch (error) {
        showDemoMessage(context, error.message.toString());
      }
    }
  }

  Widget _trackPage(Key key, {required bool guardian}) => _scroll(key, [
    Text(
      guardian ? 'Child trip tracking' : 'Trip tracking',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 5),
    const Text(
      'A simulated location preview for interface demonstration.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    if (guardian) ...[const SizedBox(height: 14), _childSelector()],
    const SizedBox(height: 14),
    _mapMock(activeTrip),
    const SizedBox(height: 13),
    _tripCard(activeTrip, child: guardian ? selectedChild.name : null),
    const SizedBox(height: 14),
    SectionTitle(
      'Route stops',
      trailing: Text(
        '${activeTrip.progress}/${activeTrip.stops.length} reached',
        style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
      ),
    ),
    const SizedBox(height: 10),
    for (var i = 0; i < activeTrip.stops.length; i++)
      _listRow(
        i < activeTrip.progress
            ? Icons.check_circle
            : i == activeTrip.progress
            ? Icons.location_on
            : Icons.radio_button_unchecked,
        i == activeTrip.progress ? 'Next stop' : 'Stop ${i + 1}',
        activeTrip.stops[i],
      ),
    const SizedBox(height: 12),
    const SurfaceCard(
      child: Row(
        children: [
          Icon(Icons.info_outline, color: GoVanColors.blue),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Location and ETA shown here are sample data. Live GPS is not connected.',
              style: TextStyle(fontSize: 12, color: GoVanColors.muted),
            ),
          ),
        ],
      ),
    ),
  ]);
  Widget _mapMock(DemoTrip trip) => Container(
    height: 220,
    decoration: BoxDecoration(
      color: const Color(0xFFE6EEF1),
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: GoVanColors.line),
    ),
    child: Stack(
      children: [
        Positioned.fill(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: CustomPaint(painter: _MapPainter()),
          ),
        ),
        Positioned(
          left: 22,
          top: 24,
          child: _mapPoint('Pickup', GoVanColors.teal),
        ),
        Positioned(
          left: 12,
          top: 12,
          child: StatusTag(
            trip.nextStop == null
                ? 'Route complete'
                : 'Next · ${trip.nextStop}',
            tone: GoVanColors.navy,
          ),
        ),
        Positioned(
          right: 25,
          bottom: 28,
          child: _mapPoint('School', GoVanColors.navy),
        ),
        Positioned(
          left: MediaQuery.sizeOf(context).width * .39,
          top: 90,
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: const BoxDecoration(
              color: Colors.white,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.directions_bus_filled,
              color: GoVanColors.blue,
            ),
          ),
        ),
        Positioned(
          left: 12,
          bottom: 12,
          child: const StatusTag('SIMULATED ROUTE', tone: GoVanColors.blue),
        ),
      ],
    ),
  );
  Widget _mapPoint(String label, Color color) => Column(
    children: [
      Icon(Icons.location_on, color: color, size: 28),
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(
          label,
          style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700),
        ),
      ),
    ],
  );
  Widget _notifications(Key key) => _scroll(key, [
    Text('Updates', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 8),
    if (repo.notifications.isEmpty)
      const _EmptyState(
        title: 'You’re all caught up',
        detail: 'New trip and booking updates appear here.',
      )
    else
      ...repo.notifications.map(
        (notification) => _notificationCard(
          notification,
          onTap: notification.isRead
              ? null
              : () => setState(() => repo.markNotificationRead(notification)),
        ),
      ),
  ]);
  Widget _notificationCard(
    DemoNotification notification, {
    VoidCallback? onTap,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 9),
    child: SurfaceCard(
      padding: EdgeInsets.zero,
      child: ListTile(
        leading: Icon(
          notification.isRead
              ? Icons.notifications_none_rounded
              : Icons.notifications_active_rounded,
          color: notification.isRead ? GoVanColors.muted : GoVanColors.teal,
        ),
        title: Text(
          notification.title,
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        subtitle: Text(
          '${notification.message}\n${notification.createdAt.toLocal()}',
        ),
        isThreeLine: true,
        trailing: notification.isRead
            ? const Icon(Icons.check, color: GoVanColors.muted)
            : const StatusTag('Unread', tone: GoVanColors.blue),
        onTap: notification.isRead ? null : onTap,
      ),
    ),
  );
  Widget _childrenPage(Key key) => _scroll(key, [
    Text('Linked students', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 5),
    const Text(
      'Switch profiles to view each child’s trip and requests.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 15),
    for (final child in repo.children)
      Padding(
        padding: const EdgeInsets.only(bottom: 11),
        child: SurfaceCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  CircleAvatar(
                    backgroundColor: const Color(0xFFEAF4F5),
                    child: Text(
                      child.name[0],
                      style: const TextStyle(
                        color: GoVanColors.navy,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          child.name,
                          style: Theme.of(context).textTheme.titleMedium,
                        ),
                        Text(
                          '${child.grade} · ${child.school}',
                          style: const TextStyle(
                            color: GoVanColors.muted,
                            fontSize: 11,
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (child.id == childId)
                    const StatusTag('Selected')
                  else
                    TextButton(
                      onPressed: () => setState(() => childId = child.id),
                      child: const Text('View'),
                    ),
                ],
              ),
              const Divider(height: 22),
              _listRow(
                Icons.route_rounded,
                child.route,
                '${child.pickup} → ${child.dropoff}',
              ),
            ],
          ),
        ),
      ),
  ]);
  Widget _activityPage(Key key) => _scroll(key, [
    Text(
      'Trip & attendance history',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 12),
    for (final item in repo.activity)
      _listRow(Icons.check_circle_outline, item.split('•').first.trim(), item),
  ]);
  Widget _morePage(Key key) => _scroll(key, [
    Text('Family tools', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 12),
    _menuRow(
      Icons.notifications_none,
      'Notifications',
      '${repo.unreadNotificationCount} unread',
      _showNotifications,
    ),
    _menuRow(
      Icons.sos_rounded,
      'Emergency support',
      'Open demo SOS options',
      () => _showSos(),
    ),
    _menuRow(
      Icons.support_agent,
      'Contact support',
      'Support channels',
      () => _support(),
    ),
    _menuRow(
      Icons.person_outline,
      'Profile & settings',
      'Demo account preferences',
      () => _profilePage(),
    ),
  ]);
  Widget _profile(Key key) => _scroll(key, [
    Text('My profile', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 12),
    _profileCard('Ayesha Khan', 'Student · Crescent Model School'),
    _menuRow(
      Icons.support_agent,
      'Help & support',
      'Contact the transport team',
      () => _support(),
    ),
    _menuRow(
      Icons.settings_outlined,
      'Account settings',
      'Local demo preferences',
      () => _profilePage(),
    ),
    _logout(),
  ]);
  Widget _driverProfile(Key key) => _scroll(key, [
    Text('Driver profile', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 12),
    _profileCard(repo.driverProfile.name, 'Driver · Demo fleet'),
    _detailCard(
      'Vehicle assignment',
      '${activeTrip.vehicle} · ${activeTrip.plate}',
      '${activeTrip.route} · Sample assignment',
      Icons.directions_bus_filled,
    ),
    const SizedBox(height: 12),
    SurfaceCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Driver details',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 12),
          TextFormField(
            initialValue: _driverPhone,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(labelText: 'Phone number'),
            onChanged: (value) => _driverPhone = value,
          ),
          const SizedBox(height: 10),
          TextFormField(
            initialValue: _driverLicenseNumber,
            decoration: const InputDecoration(labelText: 'License number'),
            onChanged: (value) => _driverLicenseNumber = value,
          ),
          const SizedBox(height: 10),
          TextFormField(
            initialValue: _driverLicenseExpiry,
            decoration: const InputDecoration(
              labelText: 'License expiry (YYYY-MM-DD)',
            ),
            onChanged: (value) => _driverLicenseExpiry = value,
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: () {
              setState(
                () => repo.saveDriverProfile(
                  phone: _driverPhone.trim(),
                  licenseNumber: _driverLicenseNumber.trim(),
                  licenseExpiry: _driverLicenseExpiry.trim(),
                ),
              );
              showDemoMessage(
                context,
                'Driver profile saved locally for this demo.',
              );
            },
            child: const Text('Save profile'),
          ),
        ],
      ),
    ),
    const SizedBox(height: 10),
    _menuRow(
      Icons.my_location,
      'Location sharing',
      _positionSubscription == null
          ? 'Start device GPS; coordinates stay on this device'
          : 'GPS active · local only',
      _toggleLocationSharing,
    ),
    _menuRow(
      Icons.support_agent,
      'Help & support',
      'Contact operations support',
      () => _support(),
    ),
    _logout(),
  ]);
  Widget _driverHome(Key key) => _scroll(key, [
    Text(
      'Good morning, ${repo.driverProfile.name}',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 5),
    const Text(
      'Your assigned trips for today.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 16),
    _driverTripCard(activeTrip),
    const SizedBox(height: 12),
    for (final trip in repo.trips.where((t) => t.id != activeTrip.id))
      Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: _driverTripCard(trip),
      ),
  ]);
  Widget _driverTripCard(DemoTrip trip) => SurfaceCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                trip.route,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            StatusTag(
              trip.status,
              tone: trip.status == 'active'
                  ? GoVanColors.teal
                  : GoVanColors.blue,
            ),
          ],
        ),
        const SizedBox(height: 7),
        Text(
          '${trip.time} · ${trip.vehicle} · ${trip.plate}',
          style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
        ),
        const SizedBox(height: 11),
        LinearProgressIndicator(
          value: trip.progress / trip.stops.length,
          backgroundColor: GoVanColors.line,
          color: GoVanColors.teal,
          minHeight: 6,
          borderRadius: BorderRadius.circular(5),
        ),
        const SizedBox(height: 8),
        Text(
          '${trip.passengers.length} students · ${trip.progress}/${trip.stops.length} route stops complete',
          style: const TextStyle(fontSize: 12),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [
            if (trip.status == 'scheduled')
              FilledButton.icon(
                onPressed: repo.canStartTrip(trip)
                    ? () => setState(() => repo.startTrip(trip))
                    : null,
                icon: const Icon(Icons.play_arrow),
                label: const Text('Start trip'),
              ),
            if (trip.status == 'active') ...[
              OutlinedButton.icon(
                onPressed: trip.nextStop == null
                    ? null
                    : () => setState(() => repo.advanceTrip(trip)),
                icon: const Icon(Icons.skip_next),
                label: const Text('Next stop'),
              ),
              FilledButton.tonal(
                onPressed: () => setState(() => repo.completeTrip(trip)),
                child: const Text('Complete trip'),
              ),
            ],
            TextButton.icon(
              onPressed: () => setState(() => index = 1),
              icon: const Icon(Icons.people_outline),
              label: const Text('Manifest'),
            ),
          ],
        ),
      ],
    ),
  );
  Widget _attendancePage(Key key) => _scroll(key, [
    Text(
      'Passenger attendance',
      style: Theme.of(context).textTheme.headlineSmall,
    ),
    const SizedBox(height: 5),
    Text(
      '${activeTrip.route} · ${activeTrip.time}',
      style: const TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 14),
    for (final p in activeTrip.passengers)
      Padding(
        padding: const EdgeInsets.only(bottom: 9),
        child: SurfaceCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      p.name,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  StatusTag(
                    p.attendance,
                    tone: p.attendance == 'Picked up'
                        ? GoVanColors.teal
                        : p.attendance == 'Absent'
                        ? GoVanColors.red
                        : GoVanColors.amber,
                  ),
                ],
              ),
              const SizedBox(height: 5),
              Text(
                'Pickup ${p.pickup} · Drop-off ${p.dropoff}',
                style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  TextButton(
                    onPressed: () =>
                        setState(() => repo.recordAttendance(p, 'Picked up')),
                    child: const Text('Picked up'),
                  ),
                  TextButton(
                    onPressed: () =>
                        setState(() => repo.recordAttendance(p, 'Absent')),
                    child: const Text('Absent'),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
  ]);
  Widget _driverRoutePage(Key key) => _scroll(key, [
    Text('Route & stops', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 6),
    const Text(
      'Mark each stop as you complete it. This is local demo progress.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 14),
    _mapMock(activeTrip),
    const SizedBox(height: 14),
    for (var i = 0; i < activeTrip.stops.length; i++)
      _listRow(
        i < activeTrip.progress
            ? Icons.check_circle
            : i == activeTrip.progress
            ? Icons.location_on
            : Icons.radio_button_unchecked,
        'Stop ${i + 1}',
        activeTrip.stops[i],
      ),
    const SizedBox(height: 12),
    FilledButton.icon(
      onPressed: () => setState(() => repo.advanceTrip(activeTrip)),
      icon: const Icon(Icons.near_me_outlined),
      label: const Text('Mark next route stop'),
    ),
  ]);
  Widget _safetyPage(Key key) => _scroll(key, [
    Text('Safety & support', style: Theme.of(context).textTheme.headlineSmall),
    const SizedBox(height: 8),
    SurfaceCard(
      child: Row(
        children: [
          const Icon(Icons.location_searching, color: GoVanColors.blue),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              _lastPosition == null
                  ? _locationStatus
                  : 'GPS fix · ${_lastPosition!.latitude.toStringAsFixed(5)}, ${_lastPosition!.longitude.toStringAsFixed(5)} · ${_lastPosition!.timestamp.toLocal()}',
              style: const TextStyle(fontSize: 13),
            ),
          ),
        ],
      ),
    ),
    const SizedBox(height: 12),
    FilledButton.tonalIcon(
      onPressed: _toggleLocationSharing,
      icon: Icon(
        _positionSubscription == null
            ? Icons.my_location
            : Icons.location_disabled_outlined,
      ),
      label: Text(
        _positionSubscription == null
            ? 'Start local GPS sharing'
            : 'Stop GPS sharing',
      ),
    ),
    const SizedBox(height: 12),
    FilledButton.icon(
      style: FilledButton.styleFrom(backgroundColor: GoVanColors.red),
      onPressed: _showSos,
      icon: const Icon(Icons.sos_rounded),
      label: const Text('Open emergency options'),
    ),
    const SizedBox(height: 12),
    _menuRow(
      Icons.report_gmailerrorred_outlined,
      'Report an incident',
      'Save a local demo incident note',
      () => _incident(),
    ),
    _menuRow(
      Icons.support_agent,
      'Operations support',
      'Support contact details',
      () => _support(),
    ),
  ]);
  Widget _profileCard(String name, String subtitle) => SurfaceCard(
    child: Row(
      children: [
        const CircleAvatar(
          radius: 25,
          backgroundColor: Color(0xFFEAF4F5),
          child: Icon(Icons.person, color: GoVanColors.navy),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(name, style: Theme.of(context).textTheme.titleMedium),
              Text(
                subtitle,
                style: const TextStyle(fontSize: 12, color: GoVanColors.muted),
              ),
            ],
          ),
        ),
      ],
    ),
  );
  Widget _menuRow(
    IconData icon,
    String title,
    String subtitle,
    VoidCallback action,
  ) => Padding(
    padding: const EdgeInsets.only(bottom: 9),
    child: InkWell(
      onTap: action,
      child: SurfaceCard(
        child: Row(
          children: [
            Icon(icon, color: GoVanColors.teal),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  Text(
                    subtitle,
                    style: const TextStyle(
                      fontSize: 11,
                      color: GoVanColors.muted,
                    ),
                  ),
                ],
              ),
            ),
            const Icon(Icons.chevron_right, color: GoVanColors.muted),
          ],
        ),
      ),
    ),
  );
  Widget _listRow(IconData icon, String title, String detail) => Padding(
    padding: const EdgeInsets.only(bottom: 9),
    child: SurfaceCard(
      child: Row(
        children: [
          Icon(icon, color: GoVanColors.teal),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 3),
                Text(
                  detail,
                  style: const TextStyle(
                    color: GoVanColors.muted,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );
  Widget _logout() => TextButton.icon(
    onPressed: () async {
      if (authService.user != null) await authService.logout();
      if (!mounted) return;
      Navigator.pushNamedAndRemoveUntil(context, '/welcome', (r) => false);
    },
    icon: const Icon(Icons.logout),
    label: Text(authService.user == null ? 'Switch demo role' : 'Log out / switch account'),
  );
  Future<void> _profilePage() => showModalBottomSheet<void>(
    context: context,
    builder: (sheetContext) => SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(22),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Demo account', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 10),
            Text('Role: $roleName'),
            Text(
              'Name: ${widget.role == UserRole.driver
                  ? repo.driverProfile.name
                  : widget.role == UserRole.guardian
                  ? 'Samira Khan'
                  : 'Ayesha Khan'}',
            ),
            const SizedBox(height: 8),
            const Text(
              'Account information is local sample data. Sign-in, password changes, and account synchronization are not connected.',
              style: TextStyle(color: GoVanColors.muted),
            ),
            const SizedBox(height: 14),
            FilledButton.icon(
              onPressed: () {
                Navigator.pop(sheetContext);
                Navigator.pushNamedAndRemoveUntil(
                  context,
                  '/welcome',
                  (r) => false,
                );
              },
              icon: const Icon(Icons.logout),
              label: const Text('Switch demo role'),
            ),
          ],
        ),
      ),
    ),
  );
  Future<void> _toggleLocationSharing() async {
    if (_positionSubscription != null) {
      await _positionSubscription?.cancel();
      if (mounted) {
        setState(() {
          _positionSubscription = null;
          _locationStatus = 'Location sharing stopped on this device.';
        });
      }
      return;
    }

    setState(() => _locationStatus = 'Checking location permission…');
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        setState(
          () => _locationStatus = 'Device location services are turned off.',
        );
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        setState(
          () => _locationStatus = 'Location permission was not granted.',
        );
        return;
      }

      setState(() => _locationStatus = 'Waiting for a device GPS fix…');
      _positionSubscription =
          Geolocator.getPositionStream(
            locationSettings: const LocationSettings(
              accuracy: LocationAccuracy.high,
              distanceFilter: 10,
            ),
          ).listen(
            (position) {
              if (!mounted) return;
              setState(() {
                _lastPosition = position;
                _locationStatus =
                    'GPS active · coordinates stay on this device.';
              });
            },
            onError: (Object error) {
              if (!mounted) return;
              setState(() {
                _positionSubscription = null;
                _locationStatus = 'GPS unavailable: $error';
              });
            },
          );
      setState(
        () => _locationStatus =
            'Location permission granted; waiting for GPS updates.',
      );
    } catch (error) {
      if (mounted) setState(() => _locationStatus = 'GPS unavailable: $error');
    }
  }

  Future<void> _showNotifications() => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    builder: (sheetContext) => StatefulBuilder(
      builder: (sheetContext, setSheet) => SafeArea(
        child: SizedBox(
          height: MediaQuery.sizeOf(sheetContext).height * .62,
          child: ListView(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Notifications · ${repo.unreadNotificationCount} unread',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ),
                  IconButton(
                    tooltip: 'Close notifications',
                    onPressed: () {
                      Navigator.pop(sheetContext);
                      setState(() {});
                    },
                    icon: const Icon(Icons.close),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              const Text(
                'Local sample updates. No push service is connected.',
                style: TextStyle(color: GoVanColors.muted),
              ),
              const SizedBox(height: 14),
              for (final notification in repo.notifications)
                _notificationCard(
                  notification,
                  onTap: notification.isRead
                      ? null
                      : () => setSheet(
                          () => repo.markNotificationRead(notification),
                        ),
                ),
            ],
          ),
        ),
      ),
    ),
  );
  Future<void> _showGuardianTracking() => showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    builder: (sheetContext) => SizedBox(
      height: MediaQuery.sizeOf(sheetContext).height * .82,
      child: Scaffold(
        backgroundColor: GoVanColors.canvas,
        body: SafeArea(
          child: Column(
            children: [
              Align(
                alignment: Alignment.centerRight,
                child: IconButton(
                  tooltip: 'Close tracking',
                  onPressed: () => Navigator.pop(sheetContext),
                  icon: const Icon(Icons.close),
                ),
              ),
              Expanded(
                child: _trackPage(
                  const ValueKey('guardian-track-sheet'),
                  guardian: true,
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
  Future<void> _support() => showModalBottomSheet<void>(
    context: context,
    builder: (ctx) => const Padding(
      padding: EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'GoVan support',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800),
          ),
          SizedBox(height: 12),
          Text(
            'For this demo, support actions are not sent. In the connected product, contact your transport organization through its verified support channel.',
          ),
          SizedBox(height: 16),
        ],
      ),
    ),
  );
  Future<void> _showSos() => showModalBottomSheet<void>(
    context: context,
    builder: (ctx) => Padding(
      padding: const EdgeInsets.all(22),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Emergency options',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 8),
          const Text(
            'This demo does not send an alert or contact emergency services.',
            style: TextStyle(color: GoVanColors.muted),
          ),
          const SizedBox(height: 14),
          if (repo.alerts.isEmpty)
            const Text(
              'No demo alerts recorded.',
              style: TextStyle(color: GoVanColors.muted),
            )
          else
            for (final alert in repo.alerts.take(3))
              ListTile(
                dense: true,
                leading: const Icon(
                  Icons.warning_amber_rounded,
                  color: GoVanColors.red,
                ),
                title: Text('Alert ${alert.id}'),
                subtitle: Text(
                  '${alert.message}\n${alert.createdAt.toLocal()}${alert.location == null ? '' : '\nLocation: ${alert.location}'}',
                ),
              ),
          const SizedBox(height: 8),
          FilledButton.icon(
            style: FilledButton.styleFrom(backgroundColor: GoVanColors.red),
            onPressed: () {
              final alert = repo.raiseSos(
                tripId: activeTrip.status == 'active' ? activeTrip.id : null,
                location: _lastPosition == null
                    ? null
                    : '${_lastPosition!.latitude}, ${_lastPosition!.longitude}',
              );
              Navigator.pop(ctx);
              setState(() {});
              showDemoMessage(
                context,
                'Local demo alert ${alert.id} recorded. No one was contacted.',
              );
            },
            icon: const Icon(Icons.sos_rounded),
            label: const Text('Record demo SOS alert'),
          ),
          const SizedBox(height: 8),
          ListTile(
            leading: const Icon(
              Icons.phone_in_talk_outlined,
              color: GoVanColors.red,
            ),
            title: const Text('Call your local emergency number'),
            subtitle: const Text(
              'Use your phone directly if there is immediate danger.',
            ),
          ),
          ListTile(
            leading: const Icon(Icons.support_agent),
            title: const Text('Contact your transport organization'),
            onTap: () {
              Navigator.pop(ctx);
              _support();
            },
          ),
        ],
      ),
    ),
  );
  Future<void> _incident() async {
    final controller = TextEditingController();
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Demo incident note'),
        content: TextField(
          controller: controller,
          maxLines: 3,
          decoration: const InputDecoration(hintText: 'Describe what happened'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, controller.text.trim()),
            child: const Text('Save locally'),
          ),
        ],
      ),
    );
    if (result != null && result.isNotEmpty && mounted) {
      setState(() => repo.addIncident(result));
      showDemoMessage(context, 'Incident note saved locally in demo activity.');
    }
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.title, required this.detail});
  final String title, detail;
  @override
  Widget build(BuildContext context) => SurfaceCard(
    child: Column(
      children: [
        const Icon(Icons.inbox_outlined, color: GoVanColors.muted, size: 34),
        const SizedBox(height: 8),
        Text(title, style: Theme.of(context).textTheme.titleMedium),
        Text(
          detail,
          textAlign: TextAlign.center,
          style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
        ),
      ],
    ),
  );
}

class _MapPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final road = Paint()
      ..color = Colors.white
      ..strokeWidth = 14
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;
    final fine = Paint()
      ..color = const Color(0xFFD3DFE4)
      ..strokeWidth = 1.3
      ..style = PaintingStyle.stroke;
    for (var i = 0; i < 4; i++) {
      final y = size.height * (.2 + i * .22);
      canvas.drawLine(Offset(0, y), Offset(size.width, y + 8), fine);
    }
    for (var i = 0; i < 5; i++) {
      final x = size.width * (.13 + i * .19);
      canvas.drawLine(Offset(x, 0), Offset(x + 10, size.height), fine);
    }
    final path = Path()
      ..moveTo(0, size.height * .78)
      ..cubicTo(
        size.width * .25,
        size.height * .85,
        size.width * .4,
        size.height * .3,
        size.width * .58,
        size.height * .48,
      )
      ..cubicTo(
        size.width * .74,
        size.height * .67,
        size.width * .8,
        size.height * .19,
        size.width,
        size.height * .24,
      );
    canvas.drawPath(path, road);
    final line = Paint()
      ..color = GoVanColors.teal
      ..strokeWidth = 3
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(path, line);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
