import 'dart:async';
import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import '../../app/theme/govan_colors.dart';
import '../../app/widgets/govan_logo.dart';
import 'api_auth.dart';
import 'models.dart';
import 'marketplace_panel.dart';

typedef _Row = Map<String, dynamic>;

String dashboardGreeting(String? name, DateTime localTime) {
  final hour = localTime.hour;
  final period = hour < 12
      ? 'morning'
      : hour < 17
      ? 'afternoon'
      : 'evening';
  final first = (name ?? '').trim().split(RegExp(r'\s+')).first;
  return first.isEmpty ? 'Good $period' : 'Good $period, $first';
}

class RoleHomeScreen extends StatefulWidget {
  const RoleHomeScreen({super.key, required this.role, this.auth});
  final AuthService? auth;
  final UserRole role;
  @override
  State<RoleHomeScreen> createState() => _RoleHomeScreenState();
}

class _RoleHomeScreenState extends State<RoleHomeScreen> {
  Timer? _liveTimer;
  Timer? _gpsTimer;
  bool _gpsSending = false;
  bool _liveLoading = false;
  int? _sharingTrip;
  int _tab = 0;
  bool _loading = true;
  bool _busy = false;
  String? _error;
  _Row? _user;
  List<_Row> _routes = [], _bookings = [], _trips = [], _children = [];
  List<_Row> _assignments = [],
      _activeTrips = [],
      _notifications = [],
      _alerts = [];
  AuthService get _auth => widget.auth ?? authService;
  ApiClient get _api => _auth.api;
  bool get _student => widget.role == UserRole.student;
  bool get _guardian => widget.role == UserRole.guardian;
  String get _role => _student
      ? 'Student'
      : _guardian
      ? 'Guardian'
      : 'Driver';
  List<(String, IconData)> get _tabs => _student
      ? [
          ('Home', Icons.home_rounded),
          ('Routes', Icons.route_rounded),
          ('Trips', Icons.directions_bus_rounded),
          ('Bookings', Icons.event_note_rounded),
          ('Updates', Icons.notifications_none_rounded),
          ('Profile', Icons.person_outline_rounded),
        ]
      : _guardian
      ? [
          ('Home', Icons.home_rounded),
          ('Routes', Icons.route_rounded),
          ('Children', Icons.family_restroom_rounded),
          ('Bookings', Icons.event_note_rounded),
          ('Profile', Icons.person_outline_rounded),
        ]
      : [
          ('Today', Icons.today_rounded),
          ('Passengers', Icons.groups_rounded),
          ('Trips', Icons.route_rounded),
          ('Safety', Icons.shield_outlined),
          ('Market', Icons.storefront_outlined),
          ('Profile', Icons.person_outline_rounded),
        ];

  @override
  void initState() {
    super.initState();
    unawaited(_load());
    if (_guardian || _student) {
      _liveTimer = Timer.periodic(
        const Duration(seconds: 10),
        (_) => _refreshTracking(),
      );
    }
  }

  @override
  void dispose() {
    _liveTimer?.cancel();
    _gpsTimer?.cancel();
    super.dispose();
  }

  bool get _foreground =>
      WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed;

  Future<void> _refreshTracking() async {
    if (!mounted || !_foreground || _liveLoading || _loading || _user == null) {
      return;
    }
    _liveLoading = true;
    try {
      final result = await Future.wait([
        _get('/trips/active-for-me'),
        _get('/notifications/'),
      ]);
      if (mounted) {
        setState(() {
          _activeTrips = _rows(result[0]);
          _notifications = _rows(result[1]);
        });
      }
    } on ApiFailure {
      if (mounted) setState(() => _activeTrips = []);
    } finally {
      _liveLoading = false;
    }
  }

  void _stopSharing() {
    _gpsTimer?.cancel();
    if (mounted) setState(() => _sharingTrip = null);
  }

  Future<void> _sendGps(int tripId) async {
    if (!_foreground || _gpsSending || _sharingTrip != tripId) return;
    _gpsSending = true;
    try {
      final position = await Geolocator.getCurrentPosition(
        timeLimit: const Duration(seconds: 8),
      );
      if (!mounted || !_foreground || _sharingTrip != tripId) return;
      await _api.request(
        '/trips/$tripId/location',
        method: 'POST',
        data: {
          'lat': position.latitude,
          'lng': position.longitude,
          'accuracy': position.accuracy,
        },
      );
    } on ApiFailure catch (error) {
      if (!mounted) return;
      _stopSharing();
      _message(error.message);
    } catch (_) {
      if (!mounted) return;
      _stopSharing();
      _message('Location sharing stopped. Check device location settings.');
    } finally {
      _gpsSending = false;
    }
  }

  Future<void> _openManifest(_Row trip) async {
    final tripId = trip['id'];
    final path = '/trips/$tripId/manifest';
    try {
      var rows = _rows(await _get(path));
      if (!mounted) return;
      await showModalBottomSheet<void>(
        context: context,
        isScrollControlled: true,
        builder: (context) => StatefulBuilder(
          builder: (context, redraw) {
            return SafeArea(
              child: FractionallySizedBox(
                heightFactor: 0.75,
                child: ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    _section('Trip attendance'),
                    if (rows.isEmpty) const Text('No assigned passengers.'),
                    for (final row in rows)
                      ListTile(
                        title: Text(row['name'].toString()),
                        subtitle: Text(
                          row['attendance'].toString().replaceAll('_', ' '),
                        ),
                        trailing: trip['status'] != 'active'
                            ? null
                            : PopupMenuButton<String>(
                                onSelected: (event) async {
                                  try {
                                    await _api.request(
                                      '/trips/$tripId/attendance/${row['passenger_id']}/$event',
                                      method: 'POST',
                                    );
                                    final refreshed = _rows(await _get(path));
                                    if (context.mounted) {
                                      redraw(() => rows = refreshed);
                                    }
                                  } on ApiFailure catch (error) {
                                    if (mounted) _message(error.message);
                                  }
                                },
                                itemBuilder: (_) => [
                                  if (row['attendance'] == 'waiting') ...[
                                    const PopupMenuItem(
                                      value: 'picked_up',
                                      child: Text('Picked up'),
                                    ),
                                    const PopupMenuItem(
                                      value: 'absent',
                                      child: Text('Absent'),
                                    ),
                                  ],
                                  if (row['attendance'] == 'picked_up')
                                    const PopupMenuItem(
                                      value: 'dropped_off',
                                      child: Text('Dropped off'),
                                    ),
                                ],
                              ),
                      ),
                  ],
                ),
              ),
            );
          },
        ),
      );
    } on ApiFailure catch (error) {
      if (mounted) _message(error.message);
    }
  }

  Future<dynamic> _get(String path) async => (await _api.request(path)).data;
  List<_Row> _rows(dynamic value) => (value as List? ?? const [])
      .whereType<Map>()
      .map((item) => _Row.from(item))
      .toList();

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final user = _Row.from(await _get('/auth/me') as Map);
      final result = await Future.wait([
        _get('/routes/'),
        (_student || _guardian)
            ? _get('/bookings/')
            : Future.value(<dynamic>[]),
        _get('/trips/'),
        _get('/notifications/'),
        _guardian ? _get('/guardian/passengers') : Future.value(<dynamic>[]),
        widget.role == UserRole.driver
            ? _get('/bookings/driver/assignments')
            : Future.value(<dynamic>[]),
        (_student || _guardian)
            ? _get('/trips/active-for-me')
            : _get('/alerts/mine'),
      ]);
      if (!mounted) return;
      setState(() {
        _user = user;
        _routes = _rows(
          result[0],
        ).where((x) => user['is_synthetic'] == true || x['is_synthetic'] != true).toList();
        _bookings = _rows(
          result[1],
        ).where((x) => user['is_synthetic'] == true || x['is_synthetic'] != true).toList();
        _trips = _rows(
          result[2],
        ).where((x) => x['is_simulated'] != true).toList();
        _notifications = _rows(result[3]);
        _children = _rows(result[4]);
        _assignments = _rows(result[5]);
        if (_student || _guardian) {
          _activeTrips = _rows(result[6]);
        } else {
          _alerts = _rows(result[6]);
        }
      });
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = 'Could not load your account data. Pull to refresh.',
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _tripAction(_Row trip, String action) async {
    setState(() => _busy = true);
    try {
      await _api.request(
        '/trips/${trip['id']}/$action',
        method: 'POST',
        data: const {},
      );
      if (action == 'end') _stopSharing();
      if (mounted) await _load();
    } on ApiFailure catch (e) {
      _message(e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _shareLocation(_Row trip) async {
    setState(() => _busy = true);
    try {
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        throw ApiFailure('Allow location access to share your trip location.');
      }
      if (!mounted) return;
      final tripId = trip['id'] as int;
      if (_sharingTrip == tripId) {
        _stopSharing();
        return;
      }
      _gpsTimer?.cancel();
      setState(() => _sharingTrip = tripId);
      _gpsTimer = Timer.periodic(
        const Duration(seconds: 10),
        (_) => _sendGps(tripId),
      );
      unawaited(_sendGps(tripId));
      _message('Sharing location while GoVan is open.');
    } on ApiFailure catch (e) {
      _message(e.message);
    } catch (_) {
      _message('Could not get your location. Check device settings.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _sendSos() async {
    setState(() => _busy = true);
    try {
      final data = <String, dynamic>{};
      final trip = (_student ? _activeTrips : _trips)
          .where((x) => x['status'] == 'active')
          .firstOrNull;
      if (trip != null) data['trip_id'] = trip['id'];
      try {
        final p = await Geolocator.getCurrentPosition();
        data['lat'] = p.latitude;
        data['lng'] = p.longitude;
      } catch (_) {}
      await _api.request('/alerts/', method: 'POST', data: data);
      await _load();
      _message(
        'SOS sent to GoVan. Contact local emergency services if needed.',
      );
    } on ApiFailure catch (e) {
      _message(e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _openNotification(_Row notification) async {
    final action = notification['read_at'] == null ? 'read' : 'unread';
    try {
      await _api.request(
        '/notifications/${notification['id']}/$action',
        method: 'PATCH',
        data: const {},
      );
      await _load();
    } on ApiFailure catch (e) {
      _message(e.message);
    }
  }

  Future<void> _logout() async {
    await _auth.logout();
    if (mounted) {
      Navigator.pushNamedAndRemoveUntil(context, '/welcome', (_) => false);
    }
  }

  void _message(String value) {
    if (mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(value)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final tabName = _tabs[_tab].$1;
    return Scaffold(
      backgroundColor: GoVanColors.canvas,
      appBar: AppBar(
        title: Row(
          children: const [
            GoVanLogo(size: GoVanLogoSize.small, brightness: Brightness.dark),
            SizedBox(width: 10),
            Flexible(
              child: Text(
                'GoVan',
                style: TextStyle(fontWeight: FontWeight.w800),
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            onPressed: _showNotifications,
            tooltip: 'Notifications',
            icon: Badge(
              isLabelVisible: _notifications.any((x) => x['read_at'] == null),
              child: const Icon(Icons.notifications_none_rounded),
            ),
          ),
          IconButton(
            onPressed: _loading ? null : _load,
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh_rounded),
          ),
          IconButton(
            onPressed: _logout,
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout_rounded),
          ),
        ],
      ),
      body: SafeArea(
        child: _loading && _user == null
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: _load,
                child: ListView(
                  key: PageStorageKey(_role + tabName),
                  padding: const EdgeInsets.fromLTRB(18, 15, 18, 28),
                  children: [
                    if (_error != null) _errorCard(_error!),
                    ..._page(),
                  ],
                ),
              ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: [
          for (final item in _tabs)
            NavigationDestination(icon: Icon(item.$2), label: item.$1),
        ],
      ),
    );
  }

  List<Widget> _page() {
    final last = _tabs.length - 1;
    if (_tab == last) return _profilePage();
    if (_student && _tab == _tabs.length - 2) {
      return _notificationsPage();
    }
    if (_student) {
      if (_tab == 1) return _routesPage();
      if (_tab == 2) {
        return _listPage(
          'Assigned trips',
          _activeTrips,
          _tripTitle,
          _tripDetail,
        ).followedBy([
          ..._activeTrips.map(_guardianLiveTripCard),
          OutlinedButton(
            onPressed: _busy ? null : _sendSos,
            child: const Text('Send in-app SOS'),
          ),
        ]).toList();
      }
      if (_tab == 3) {
        return [
          _section('Booking history'),
          if (_bookings.isEmpty)
            _empty('No bookings yet', 'Your route bookings will appear here.')
          else
            ..._bookings.map(_guardianBookingCard),
        ];
      }
      return [
        StudentTransportPanel(api: _api),
        ..._homePage(
          'My bookings',
          _bookings,
          'No bookings yet',
          'Approved booking information will appear here.',
          'My trips',
          _activeTrips,
        ),
      ];
    }
    if (_guardian) {
      if (_tab == 1) return _guardianRoutesPage();
      if (_tab == 2) return _guardianChildrenPage();
      if (_tab == 3) return _guardianBookingsPage();
      return [
        MarketplacePanel(api: _api, children: _children),
        ..._guardianHomePage(),
      ];
    }
    if (_tab == last - 1) return [MarketplacePanel(api: _api)];
    if (_tab == 1) {
      return _listPage(
        'Passenger assignments',
        _assignments,
        (x) => x['student_name']?.toString() ?? 'Passenger',
        (x) =>
            '${x['boarding_stop_name'] ?? 'Pickup not set'} to ${x['dropoff_stop_name'] ?? 'Drop-off not set'}',
      );
    }
    if (_tab == 2) {
      return _listPage(
        'Assigned trips',
        _trips,
        _tripTitle,
        _tripDetail,
        driverActions: true,
      );
    }
    if (_tab == 3) return _safetyPage();
    return _homePage(
      'Upcoming trips',
      _trips.where((x) => x['status'] != 'completed').toList(),
      'No assigned trips',
      'Trips assigned by your organization will appear here.',
      'Passenger assignments',
      _assignments,
    );
  }

  List<Widget> _homePage(
    String firstTitle,
    List<_Row> first,
    String emptyTitle,
    String emptyText,
    String secondTitle,
    List<_Row> second,
  ) => [
    Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Text(
        dashboardGreeting(_user?['name'] as String?, DateTime.now()),
        style: const TextStyle(
          fontSize: 24,
          fontWeight: FontWeight.w800,
          color: GoVanColors.navy,
        ),
      ),
    ),
    _metric(firstTitle, first.length),
    _metric(secondTitle, second.length),
    _section(firstTitle),
    if (first.isEmpty)
      _empty(emptyTitle, emptyText)
    else if (_student && firstTitle == 'My bookings')
      ...first.take(5).map(_guardianBookingCard)
    else
      ...first
          .take(5)
          .map((x) => _record(x, _recordTitle(x), _recordDetail(x))),
    _section(secondTitle),
    if (second.isEmpty)
      _empty(
        'No records yet',
        'New information from your organization will appear here.',
      )
    else
      ...second
          .take(5)
          .map((x) => _record(x, _recordTitle(x), _recordDetail(x))),
  ];

  List<Widget> _guardianHomePage() => [
    _guardianWelcomeCard(),
    const SizedBox(height: 12),
    Row(
      children: [
        Expanded(
          child: _parentMetric(
            'Children',
            _children.length,
            Icons.family_restroom_rounded,
            GoVanColors.teal,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: _parentMetric(
            'Active trips',
            _activeTrips.length,
            Icons.directions_bus_rounded,
            GoVanColors.sky,
          ),
        ),
      ],
    ),
    _section('Your children'),
    if (_children.isEmpty)
      _empty(
        'No children linked yet',
        'Contact your organization admin to connect your child to your account.',
      )
    else
      ..._children.map(_guardianChildCard),
    Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        _section('Live journeys'),
        if (_activeTrips.isNotEmpty)
          TextButton(
            onPressed: () => setState(() => _tab = 3),
            child: const Text('Bookings'),
          ),
      ],
    ),
    if (_activeTrips.isEmpty)
      _empty(
        'No active journeys',
        'When a linked child has an assigned trip in progress, live updates will appear here.',
      )
    else
      ..._activeTrips.map(_guardianLiveTripCard),
    _section('Recent booking requests'),
    if (_bookings.isEmpty)
      _empty(
        'No requests yet',
        'Find a route to request transport for a linked child.',
      )
    else
      ..._bookings.take(3).map(_guardianBookingCard),
    const SizedBox(height: 10),
    FilledButton.icon(
      onPressed: () => setState(() => _tab = 1),
      icon: const Icon(Icons.search_rounded),
      label: const Text('Find a route'),
    ),
  ];

  Widget _guardianWelcomeCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [GoVanColors.navy, Color(0xFF087E8B), GoVanColors.teal],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(24),
        boxShadow: [
          BoxShadow(
            color: GoVanColors.teal.withValues(alpha: .22),
            blurRadius: 20,
            offset: const Offset(0, 9),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: .16),
                  borderRadius: BorderRadius.circular(15),
                ),
                child: const Icon(Icons.shield_rounded, color: Colors.white),
              ),
              const Spacer(),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 11,
                  vertical: 7,
                ),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: .16),
                  borderRadius: BorderRadius.circular(30),
                ),
                child: Row(
                  children: [
                    const Icon(
                      Icons.lock_outline_rounded,
                      color: Colors.white,
                      size: 14,
                    ),
                    const SizedBox(width: 5),
                    Text(
                      _children.isEmpty ? 'Account ready' : 'Family connected',
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),
          Text(
            dashboardGreeting(_user?['name'] as String?, DateTime.now()),
            style: const TextStyle(
              color: Colors.white,
              fontSize: 22,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 5),
          const Text(
            'Your family’s rides, together in one place.',
            style: TextStyle(color: Color(0xFFE5FFFF), height: 1.35),
          ),
          const SizedBox(height: 18),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: Colors.white,
                foregroundColor: GoVanColors.navy,
              ),
              onPressed: () => setState(() => _tab = 1),
              icon: const Icon(Icons.route_rounded),
              label: const Text('Explore routes'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _parentMetric(String title, int value, IconData icon, Color color) =>
      Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 15),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(19),
          border: Border.all(color: GoVanColors.line),
        ),
        child: Row(
          children: [
            Container(
              width: 42,
              height: 42,
              decoration: BoxDecoration(
                color: color.withValues(alpha: .11),
                borderRadius: BorderRadius.circular(14),
              ),
              child: Icon(icon, color: color),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '$value',
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                      color: GoVanColors.navy,
                    ),
                  ),
                  Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 11,
                      color: GoVanColors.muted,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      );

  Widget _guardianChildCard(_Row child) {
    final name = child['name']?.toString() ?? 'Child';
    final initials = name
        .trim()
        .split(RegExp(r'\s+'))
        .take(2)
        .map((part) => part.isEmpty ? '' : part[0].toUpperCase())
        .join();
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 5),
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(19),
        border: Border.all(color: GoVanColors.line),
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 25,
            backgroundColor: const Color(0xFFE4F7F6),
            child: Text(
              initials,
              style: const TextStyle(
                color: GoVanColors.teal,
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
                  name,
                  style: const TextStyle(
                    fontWeight: FontWeight.w800,
                    color: GoVanColors.navy,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  '${child['relationship'] ?? 'Linked passenger'} · ${child['email'] ?? ''}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: GoVanColors.muted,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
          IconButton.filledTonal(
            tooltip: 'Find routes',
            onPressed: _routes.isEmpty ? null : () => setState(() => _tab = 1),
            icon: const Icon(Icons.search_rounded),
          ),
        ],
      ),
    );
  }

  Widget _guardianLiveTripCard(_Row trip) {
    final lastUpdate = DateTime.tryParse(
      trip['last_location_at']?.toString() ?? '',
    );
    final stale =
        lastUpdate != null &&
        DateTime.now().difference(lastUpdate) > const Duration(seconds: 60);
    final freshness = lastUpdate == null
        ? 'GPS unavailable'
        : '${stale ? "Stale GPS" : "GPS current"} · Last update ${_time(trip['last_location_at'])}';
    final progress = trip['next_stop_name'] == null
        ? 'Trip in progress'
        : 'Next stop · ${trip['next_stop_name']}';
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 5),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: const Color(0xFFBDEAE5)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 42,
                height: 42,
                decoration: BoxDecoration(
                  color: const Color(0xFFE3F8F5),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: const Icon(
                  Icons.directions_bus_rounded,
                  color: GoVanColors.teal,
                ),
              ),
              const SizedBox(width: 11),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      trip['passenger_name']?.toString() ?? 'Your child',
                      style: const TextStyle(
                        fontWeight: FontWeight.w800,
                        color: GoVanColors.navy,
                      ),
                    ),
                    Text(
                      trip['route_name']?.toString() ?? 'Assigned route',
                      style: const TextStyle(
                        color: GoVanColors.muted,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.circle, size: 9, color: GoVanColors.success),
              const SizedBox(width: 5),
              const Text(
                'LIVE',
                style: TextStyle(
                  color: GoVanColors.success,
                  fontSize: 10,
                  fontWeight: FontWeight.w800,
                  letterSpacing: .7,
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: const LinearProgressIndicator(
              minHeight: 6,
              value: null,
              color: GoVanColors.teal,
              backgroundColor: Color(0xFFE9F1F4),
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              const Icon(
                Icons.near_me_outlined,
                color: GoVanColors.teal,
                size: 17,
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  progress,
                  style: const TextStyle(
                    color: GoVanColors.ink,
                    fontWeight: FontWeight.w600,
                    fontSize: 12,
                  ),
                ),
              ),
              if (trip['eta_minutes'] != null)
                Text(
                  '${trip['eta_minutes']} min estimate',
                  style: const TextStyle(
                    color: GoVanColors.teal,
                    fontWeight: FontWeight.w800,
                  ),
                ),
            ],
          ),
          if (trip['is_simulated'] == true)
            const Text('Simulated vehicle location'),
          Padding(
            padding: const EdgeInsets.only(top: 5),
            child: Text(
              freshness,
              style: const TextStyle(color: GoVanColors.muted, fontSize: 11),
            ),
          ),
        ],
      ),
    );
  }

  List<Widget> _guardianRoutesPage() => [
    _section('Find transport'),
    const Text(
      'Choose a route that works for your family.',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 12),
    if (_children.isEmpty)
      _empty(
        'Link a child first',
        'Your organization admin needs to connect a child to your account before you can request a ride.',
      ),
    if (_routes.isEmpty)
      _empty(
        'No routes available',
        'Your organization has not published any routes yet.',
      ),
    ..._routes.map((route) => _guardianRouteCard(route)),
  ];

  Widget _guardianRouteCard(_Row route) {
    final stops = (route['stops'] as List? ?? const [])
        .whereType<Map>()
        .toList();
    final seats = route['seats_left'];
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 6),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: GoVanColors.line),
        boxShadow: [
          BoxShadow(
            color: GoVanColors.navy.withValues(alpha: .035),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: const Color(0xFFE7F4FF),
                  borderRadius: BorderRadius.circular(15),
                ),
                child: const Icon(Icons.route_rounded, color: GoVanColors.sky),
              ),
              const SizedBox(width: 11),
              Expanded(
                child: Text(
                  route['name']?.toString() ?? 'Route',
                  style: const TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w800,
                    color: GoVanColors.navy,
                  ),
                ),
              ),
              if (seats != null) _seatBadge(seats),
            ],
          ),
          const SizedBox(height: 13),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Padding(
                padding: EdgeInsets.only(top: 2),
                child: Icon(
                  Icons.circle_outlined,
                  color: GoVanColors.teal,
                  size: 16,
                ),
              ),
              const SizedBox(width: 9),
              Expanded(
                child: Text(
                  stops.map((x) => x['name'].toString()).join('  ·  '),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: GoVanColors.ink,
                    fontSize: 12,
                    height: 1.45,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              const Icon(
                Icons.schedule_rounded,
                size: 16,
                color: GoVanColors.muted,
              ),
              const SizedBox(width: 6),
              Text(
                '${route['pickup_time'] ?? 'Schedule available'}',
                style: const TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
              const Spacer(),
              TextButton.icon(
                onPressed: _busy || _children.isEmpty || stops.length < 2
                    ? null
                    : () => _requestRide(route),
                icon: const Icon(Icons.send_rounded, size: 16),
                label: const Text('Request ride'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _seatBadge(dynamic seats) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
    decoration: BoxDecoration(
      color: const Color(0xFFE8F7F0),
      borderRadius: BorderRadius.circular(20),
    ),
    child: Text(
      '$seats seats',
      style: const TextStyle(
        fontSize: 10,
        color: Color(0xFF25815E),
        fontWeight: FontWeight.w700,
      ),
    ),
  );

  List<Widget> _guardianChildrenPage() => [
    _section('Your children'),
    const Text(
      'Linked by your organization',
      style: TextStyle(color: GoVanColors.muted),
    ),
    const SizedBox(height: 10),
    if (_children.isEmpty)
      _empty(
        'No children linked yet',
        'Contact your organization admin to connect your child to your account.',
      ),
    ..._children.map(_guardianChildCard),
    if (_children.isNotEmpty) ...[
      _section('Current journeys'),
      if (_activeTrips.isEmpty)
        _empty(
          'No active journeys',
          'Live trip status appears here while a child is travelling.',
        ),
      ..._activeTrips.map(_guardianLiveTripCard),
    ],
  ];

  List<Widget> _guardianBookingsPage() => [
    Row(
      children: [
        Expanded(child: _section('Ride requests')),
        TextButton.icon(
          onPressed: () => setState(() => _tab = 1),
          icon: const Icon(Icons.add_rounded),
          label: const Text('New'),
        ),
      ],
    ),
    if (_bookings.isEmpty)
      _empty(
        'No requests yet',
        'Your route and ride requests will appear here.',
      ),
    ..._bookings.map(_guardianBookingCard),
  ];

  Widget _guardianBookingCard(_Row booking) => Container(
    margin: const EdgeInsets.symmetric(vertical: 5),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(17),
      border: Border.all(color: GoVanColors.line),
    ),
    child: Column(
      children: [
    ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 5),
      leading: Container(
        width: 42,
        height: 42,
        decoration: BoxDecoration(
          color: const Color(0xFFFFF4E4),
          borderRadius: BorderRadius.circular(14),
        ),
        child: const Icon(
          Icons.event_available_rounded,
          color: Color(0xFFBC7A21),
        ),
      ),
      title: Text(
        _bookingTitle(booking),
        style: const TextStyle(
          fontWeight: FontWeight.w800,
          color: GoVanColors.navy,
        ),
      ),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 4),
        child: Text(
          _bookingDetail(booking),
          style: const TextStyle(color: GoVanColors.muted, height: 1.4),
        ),
      ),
      trailing: _guardian && booking['status'] == 'pending'
          ? PopupMenuButton<String>(
              tooltip: 'Request options',
              onSelected: (_) => _cancelGuardianBooking(booking),
              itemBuilder: (_) => const [
                PopupMenuItem(value: 'cancel', child: Text('Cancel request')),
              ],
            )
          : _bookingStatus(booking['status']?.toString() ?? 'pending'),
    ),
        Align(
          alignment: Alignment.centerRight,
          child: TextButton.icon(
            onPressed: _busy ? null : () => _rebookRoute(booking),
            icon: const Icon(Icons.replay_rounded, size: 18),
            label: const Text('Book again'),
          ),
        ),
      ],
    ),
  );

  Future<void> _rebookRoute(_Row booking) async {
    if (_busy) return;
    if (_guardian && !_children.any((child) => child['id'] == booking['passenger_id'])) {
      _message('This passenger is no longer linked to your account.');
      return;
    }
    final routeId = booking['route_id'];
    if (routeId == null) {
      _message('This route is no longer available.');
      return;
    }
    setState(() => _busy = true);
    try {
      final route = _Row.from(await _get('/routes/$routeId') as Map);
      if (!mounted) return;
      setState(() => _busy = false);
      await _requestRide(route, previous: booking);
    } on ApiFailure catch (e) {
      if (mounted) _message(e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _cancelGuardianBooking(_Row booking) async {
    try {
      await _api.request(
        '/bookings/requests/${booking['id']}/cancel',
        method: 'PATCH',
        data: const {},
      );
      await _load();
      _message('Ride request cancelled.');
    } on ApiFailure catch (e) {
      _message(e.message);
    }
  }

  Widget _bookingStatus(String status) {
    final color = switch (status.toLowerCase()) {
      'confirmed' || 'completed' => const Color(0xFF25815E),
      'rejected' || 'cancelled' => GoVanColors.error,
      _ => const Color(0xFFBC7A21),
    };
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: .1),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        status,
        style: TextStyle(
          color: color,
          fontWeight: FontWeight.w700,
          fontSize: 10,
        ),
      ),
    );
  }

  Future<void> _showNotifications() async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: GoVanColors.canvas,
      builder: (sheetContext) => SafeArea(
        child: SizedBox(
          height: MediaQuery.sizeOf(sheetContext).height * .68,
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 4, 20, 12),
                child: Row(
                  children: [
                    const Icon(
                      Icons.notifications_active_rounded,
                      color: GoVanColors.teal,
                    ),
                    const SizedBox(width: 9),
                    const Text(
                      'Family updates',
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w800,
                        color: GoVanColors.navy,
                      ),
                    ),
                    const Spacer(),
                    Text(
                      '${_notifications.where((x) => x['read_at'] == null).length} new',
                      style: const TextStyle(
                        color: GoVanColors.muted,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: _notifications.isEmpty
                    ? _empty(
                        'You’re all caught up',
                        'Trip and booking updates will appear here.',
                      )
                    : ListView(
                        padding: const EdgeInsets.symmetric(horizontal: 14),
                        children: [
                          ..._notifications.map(
                            (item) => _record(
                              item,
                              item['title']?.toString() ?? 'Update',
                              '${item['message'] ?? ''}\n${_date(item['created_at'])}',
                              action: TextButton(
                                onPressed: () async {
                                  await _openNotification(item);
                                  if (sheetContext.mounted) {
                                    Navigator.pop(sheetContext);
                                  }
                                },
                                child: Text(
                                  item['read_at'] == null
                                      ? 'Mark read'
                                      : 'Mark unread',
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  List<Widget> _listPage(
    String title,
    List<_Row> rows,
    String Function(_Row) heading,
    String Function(_Row) detail, {
    bool driverActions = false,
  }) => [
    _section(title),
    if (rows.isEmpty)
      _empty(
        'No records available',
        'There is no live information for your account yet.',
      )
    else
      ...rows.map(
        (row) => _record(
          row,
          heading(row),
          detail(row),
          driverActions: driverActions,
        ),
      ),
  ];

  List<Widget> _routesPage() => [
    _section('Routes in your organization'),
    if (_routes.isEmpty)
      _empty(
        'No routes available',
        'Your organization has not published routes yet.',
      )
    else
      ..._routes.map(
        (route) => _record(
          route,
          _routeTitle(route),
          _routeDetail(route),
          action: TextButton(
            onPressed: _busy ? null : () => _requestRide(route),
            child: const Text('Request'),
          ),
        ),
      ),
  ];

  Future<void> _requestRide(_Row route, {_Row? previous}) async {
    final stops = (route['stops'] as List? ?? const [])
        .whereType<Map>()
        .toList();
    if (stops.length < 2) {
      _message('This route does not have enough stops for a booking request.');
      return;
    }
    if (_guardian && _children.isEmpty) {
      _message(
        'Ask your organization admin to link a passenger to your account first.',
      );
      return;
    }
    final result = await showDialog<_Row>(
      context: context,
      builder: (_) => _RideRequestDialog(
        route: route,
        children: _children,
        requireStudent: _guardian,
        previous: previous,
      ),
    );
    if (result == null || !mounted) return;
    setState(() => _busy = true);
    try {
      await _api.request('/bookings/requests', method: 'POST', data: result);
      await _load();
      _message('Your ride request was submitted.');
    } on ApiFailure catch (e) {
      _message(e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  List<Widget> _notificationsPage() => [
    _section('Notifications'),
    if (_notifications.isEmpty)
      _empty('No updates yet', 'Booking and trip updates will appear here.')
    else
      ..._notifications.map(
        (x) => _record(
          x,
          x['title']?.toString() ?? 'Update',
          '${x['message'] ?? ''}\n${_date(x['created_at'])}',
          onTap: () => _openNotification(x),
        ),
      ),
  ];

  List<Widget> _safetyPage() => [
    _section('Safety'),
    _record(
      {},
      'Emergency alert',
      'Send an alert to your organization. Device location is attached when available.',
      action: FilledButton(
        onPressed: _busy ? null : _sendSos,
        child: const Text('Send SOS'),
      ),
    ),
    _section('My alerts'),
    if (_alerts.isEmpty)
      _empty('No alerts recorded', 'Alerts sent from your account appear here.')
    else
      ..._alerts.map(
        (x) => _record(x, 'Alert ${x['status'] ?? ''}', _date(x['created_at'])),
      ),
  ];

  List<Widget> _profilePage() {
    final u = _user ?? <String, dynamic>{};
    return [
      _section('My profile'),
      _record(
        u,
        u['name']?.toString() ?? 'Account',
        u['email']?.toString() ?? '',
      ),
      _detail('Account type', _role),
      _detail(
        'Organization',
        u['organization_id'] == null
            ? 'Not assigned'
            : 'Organization #${u['organization_id']}',
      ),
      _detail('Account status', u['is_active'] == true ? 'Active' : 'Inactive'),
      _detail('Phone', u['phone']?.toString() ?? 'Not provided'),
      if (widget.role == UserRole.driver) ...[
        _detail(
          'License number',
          u['license_number']?.toString() ?? 'Not provided',
        ),
        _detail(
          'License expiry',
          u['license_expiry']?.toString() ?? 'Not provided',
        ),
      ],
      const SizedBox(height: 16),
      OutlinedButton.icon(
        onPressed: _logout,
        icon: const Icon(Icons.logout_rounded),
        label: const Text('Sign out'),
      ),
    ];
  }

  Widget _record(
    _Row row,
    String title,
    String detail, {
    Widget? action,
    VoidCallback? onTap,
    bool driverActions = false,
  }) {
    Widget? trailing = action;
    if (driverActions) {
      final status = row['status']?.toString();
      if (status == 'scheduled') {
        trailing = TextButton(
          onPressed: _busy ? null : () => _tripAction(row, 'start'),
          child: const Text('Start'),
        );
      }
      if (status == 'active') {
        trailing = PopupMenuButton<String>(
          onSelected: (value) => switch (value) {
            'end' => _tripAction(row, 'end'),
            'manifest' => _openManifest(row),
            _ => _shareLocation(row),
          },
          itemBuilder: (_) => [
            PopupMenuItem(
              value: 'location',
              child: Text(
                _sharingTrip == row['id']
                    ? 'Stop sharing location'
                    : 'Share live location',
              ),
            ),
            const PopupMenuItem(
              value: 'manifest',
              child: Text('Trip attendance'),
            ),
            const PopupMenuItem(value: 'end', child: Text('Complete trip')),
          ],
        );
      }
    }
    return Card(
      color: Colors.white,
      elevation: 0,
      margin: const EdgeInsets.symmetric(vertical: 5),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(15),
        side: const BorderSide(color: GoVanColors.line),
      ),
      child: ListTile(
        onTap: onTap,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 5),
        leading: Icon(
          row.containsKey('service_date')
              ? Icons.directions_bus_rounded
              : Icons.circle_outlined,
          color: GoVanColors.teal,
        ),
        title: Text(
          title,
          style: const TextStyle(
            fontWeight: FontWeight.w700,
            color: GoVanColors.ink,
          ),
        ),
        subtitle: Text(
          detail,
          style: const TextStyle(color: GoVanColors.muted, height: 1.35),
        ),
        trailing: trailing,
      ),
    );
  }

  String _recordTitle(_Row x) =>
      x['route_name']?.toString() ??
      x['name']?.toString() ??
      x['title']?.toString() ??
      'Record';
  String _recordDetail(_Row x) => x.containsKey('service_date')
      ? _tripDetail(x)
      : x.containsKey('route_name')
      ? _bookingDetail(x)
      : x['email']?.toString() ?? '';
  String _routeTitle(_Row x) => x['name']?.toString() ?? 'Route';
  String _routeDetail(_Row x) {
    final stops = (x['stops'] as List? ?? const [])
        .whereType<Map>()
        .map((s) => s['name'].toString())
        .join(' → ');
    return stops.isEmpty ? 'No stops listed' : stops;
  }

  String _tripTitle(_Row x) =>
      _routes
          .where((r) => r['id'] == x['route_id'])
          .firstOrNull?['name']
          ?.toString() ??
      'Route ${x['route_id'] ?? ''}';
  String _tripDetail(_Row x) =>
      '${x['status'] ?? 'Trip'} · ${x['service_date'] ?? 'Date not set'}';
  String _bookingTitle(_Row x) => x['route_name']?.toString() ?? 'Booking';
  String _bookingDetail(_Row x) =>
      '${x['status'] ?? ''} · ${x['service_date'] ?? 'Date not set'}\n${x['boarding_stop_name'] ?? 'Pickup not set'} → ${x['dropoff_stop_name'] ?? 'Drop-off not set'}';

  Widget _metric(String title, int value) => Card(
    color: Colors.white,
    elevation: 0,
    child: ListTile(
      leading: const Icon(Icons.assessment_outlined, color: GoVanColors.teal),
      title: Text(
        value.toString(),
        style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800),
      ),
      subtitle: Text(title),
    ),
  );
  Widget _section(String text) => Padding(
    padding: const EdgeInsets.only(top: 14, bottom: 7),
    child: Text(
      text,
      style: const TextStyle(
        fontSize: 17,
        fontWeight: FontWeight.w800,
        color: GoVanColors.navy,
      ),
    ),
  );
  Widget _detail(String label, String value) => ListTile(
    dense: true,
    contentPadding: EdgeInsets.zero,
    title: Text(
      label,
      style: const TextStyle(fontSize: 12, color: GoVanColors.muted),
    ),
    subtitle: Text(
      value,
      style: const TextStyle(fontSize: 15, color: GoVanColors.ink),
    ),
  );
  Widget _empty(String title, String detail) => Container(
    margin: const EdgeInsets.symmetric(vertical: 5),
    padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: GoVanColors.line),
    ),
    child: Column(
      children: [
        const Icon(Icons.inbox_outlined, color: GoVanColors.muted),
        const SizedBox(height: 8),
        Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 4),
        Text(
          detail,
          textAlign: TextAlign.center,
          style: const TextStyle(color: GoVanColors.muted),
        ),
      ],
    ),
  );
  Widget _errorCard(String message) => Card(
    color: const Color(0xFFFFF0F0),
    child: Padding(
      padding: const EdgeInsets.all(12),
      child: Text(message, style: const TextStyle(color: GoVanColors.error)),
    ),
  );
  String _date(dynamic value) {
    if (value == null) return '';
    final d = DateTime.tryParse(value.toString());
    return d == null
        ? value.toString()
        : d.toLocal().toString().split(' ').first;
  }

  String _time(dynamic value) {
    final parsed = DateTime.tryParse(value?.toString() ?? '')?.toLocal();
    if (parsed == null) return 'recently';
    final hour = parsed.hour % 12 == 0 ? 12 : parsed.hour % 12;
    final minute = parsed.minute.toString().padLeft(2, '0');
    return '$hour:$minute ${parsed.hour >= 12 ? 'PM' : 'AM'}';
  }
}

class _RideRequestDialog extends StatefulWidget {
  const _RideRequestDialog({
    required this.route,
    required this.children,
    required this.requireStudent,
    this.previous,
  });
  final _Row route;
  final List<_Row> children;
  final bool requireStudent;
  final _Row? previous;

  @override
  State<_RideRequestDialog> createState() => _RideRequestDialogState();
}

class _RideRequestDialogState extends State<_RideRequestDialog> {
  int? _pickup, _dropoff, _student;
  bool _previousStopsUnavailable = false;
  DateTime _date = DateTime.now();
  List<_Row> get _stops => (widget.route['stops'] as List? ?? const [])
      .whereType<Map>()
      .map((item) => _Row.from(item))
      .toList();

  @override
  void initState() {
    super.initState();
    if (widget.children.isNotEmpty) {
      final previousStudent = widget.previous?['passenger_id'];
      _student = widget.children.any((child) => child['id'] == previousStudent)
          ? previousStudent as int
          : widget.children.first['id'] as int;
    }
    final previousPickup = widget.previous?['boarding_stop_id'];
    final previousDropoff = widget.previous?['dropoff_stop_id'];
    if (_stops.any((stop) => stop['id'] == previousPickup)) {
      _pickup = previousPickup as int;
      final pickupSequence = _stops.firstWhere((stop) => stop['id'] == _pickup)['sequence'] as int;
      if (_stops.any((stop) => stop['id'] == previousDropoff && (stop['sequence'] as int) > pickupSequence)) {
        _dropoff = previousDropoff as int;
      }
    }
    _previousStopsUnavailable = widget.previous != null && (_pickup == null || _dropoff == null);
  }

  @override
  Widget build(BuildContext context) {
    final stops = _stops;
    final pickupSequence =
        stops.where((x) => x['id'] == _pickup).firstOrNull?['sequence'] as int?;
    final dropOptions = stops
        .where(
          (x) =>
              pickupSequence == null || (x['sequence'] as int) > pickupSequence,
        )
        .toList();
    return AlertDialog(
      title: Text(
        '${widget.previous == null ? 'Request ride' : 'Book same route'} · ${widget.route['name']?.toString() ?? 'Route'}',
      ),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (_previousStopsUnavailable)
              const Padding(
                padding: EdgeInsets.only(bottom: 12),
                child: Text('Previous stops are unavailable. Choose stops on this route.'),
              ),
            if (widget.requireStudent)
              DropdownButtonFormField<int>(
                initialValue: _student,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Passenger'),
                items: widget.children
                    .map(
                      (x) => DropdownMenuItem<int>(
                        value: x['id'] as int,
                        child: Text(
                          x['name'].toString(),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    )
                    .toList(),
                onChanged: (value) => setState(() => _student = value),
              ),
            DropdownButtonFormField<int>(
              initialValue: _pickup,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Pickup stop'),
              items: stops
                  .map(
                    (x) => DropdownMenuItem<int>(
                      value: x['id'] as int,
                      child: Text(
                        x['name'].toString(),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  )
                  .toList(),
              onChanged: (value) => setState(() {
                _pickup = value;
                _dropoff = null;
              }),
            ),
            DropdownButtonFormField<int>(
              key: ValueKey(_pickup),
              initialValue: _dropoff,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Drop-off stop'),
              items: dropOptions
                  .map(
                    (x) => DropdownMenuItem<int>(
                      value: x['id'] as int,
                      child: Text(
                        x['name'].toString(),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  )
                  .toList(),
              onChanged: (value) => setState(() => _dropoff = value),
            ),
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Service date'),
              subtitle: Text(_date.toIso8601String().split('T').first),
              trailing: const Icon(Icons.calendar_today_rounded),
              onTap: () async {
                final selected = await showDatePicker(
                  context: context,
                  initialDate: _date,
                  firstDate: DateTime.now(),
                  lastDate: DateTime.now().add(const Duration(days: 365)),
                );
                if (selected != null) setState(() => _date = selected);
              },
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed:
              _pickup == null ||
                  _dropoff == null ||
                  (widget.requireStudent && _student == null)
              ? null
              : () => Navigator.pop(context, <String, dynamic>{
                  'route_id': widget.route['id'],
                  'service_date': _date.toIso8601String().split('T').first,
                  'boarding_stop_id': _pickup,
                  'dropoff_stop_id': _dropoff,
                  if (widget.requireStudent) 'student_id': _student,
                }),
          child: const Text('Submit request'),
        ),
      ],
    );
  }
}
