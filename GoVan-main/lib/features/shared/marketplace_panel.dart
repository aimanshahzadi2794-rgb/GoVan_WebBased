import 'dart:async';

import 'package:flutter/material.dart';

import 'api_auth.dart';

typedef _Row = Map<String, dynamic>;

Future<Map<String, dynamic>?> marketplaceForm(
  BuildContext context,
  String title,
  Map<String, String> fields, {
  Set<String> secrets = const {},
}) => showDialog<_Row>(
  context: context,
  builder: (context) => _MarketplaceForm(title, fields, secrets),
);

class _MarketplaceForm extends StatefulWidget {
  const _MarketplaceForm(this.title, this.fields, this.secrets);
  final String title;
  final Map<String, String> fields;
  final Set<String> secrets;

  @override
  State<_MarketplaceForm> createState() => _MarketplaceFormState();
}

class _MarketplaceFormState extends State<_MarketplaceForm> {
  final _key = GlobalKey<FormState>();
  final _values = <String, dynamic>{};

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(widget.title),
    content: SingleChildScrollView(
      child: Form(
        key: _key,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final field in widget.fields.entries)
              TextFormField(
                initialValue: field.value,
                decoration: InputDecoration(labelText: field.key),
                obscureText: widget.secrets.contains(field.key),
                validator: (value) =>
                    value == null || value.trim().isEmpty ? 'Required' : null,
                onSaved: (value) => _values[field.key] =
                    widget.secrets.contains(field.key) ? value! : value!.trim(),
              ),
          ],
        ),
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
      FilledButton(
        onPressed: () {
          if (!_key.currentState!.validate()) return;
          _key.currentState!.save();
          Navigator.pop(context, _values);
        },
        child: const Text('Continue'),
      ),
    ],
  );
}

class MarketplacePanel extends StatefulWidget {
  const MarketplacePanel({super.key, required this.api, this.children});
  final ApiClient api;
  final List<Map<String, dynamic>>? children;

  @override
  State<MarketplacePanel> createState() => _MarketplacePanelState();
}

class _MarketplacePanelState extends State<MarketplacePanel> {
  final _pickup = TextEditingController();
  final _destination = TextEditingController();
  final _min = TextEditingController();
  final _max = TextEditingController();
  List<_Row>? _results;
  List<_Row> _arrangements = [],
      _vehicles = [],
      _listings = [],
      _memberships = [];
  _Row? _profile;
  String? _message;
  bool _busy = false;
  bool _polling = false;
  Timer? _refreshTimer;
  bool get _parent => widget.children != null;
  static const _arrangementPath = '/marketplace/arrangements';

  @override
  void initState() {
    super.initState();
    _refreshTimer = Timer.periodic(const Duration(seconds: 10), (_) async {
      if (!mounted ||
          _busy ||
          _polling ||
          WidgetsBinding.instance.lifecycleState != AppLifecycleState.resumed) {
        return;
      }
      _polling = true;
      try {
        final rows = await _list(_arrangementPath);
        if (mounted && !_busy) setState(() => _arrangements = rows);
      } on ApiFailure catch (error) {
        if (mounted && !_busy) setState(() => _message = error.message);
      } finally {
        _polling = false;
      }
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _run(_refresh);
    });
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    for (final controller in [_pickup, _destination, _min, _max]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<dynamic> _request(
    String path, [
    String method = 'GET',
    _Row? data,
  ]) async => (await widget.api.request(path, method: method, data: data)).data;

  Future<List<_Row>> _list(String path) async => (await _request(path) as List)
      .map((row) => _Row.from(row as Map))
      .toList();

  Future<void> _refresh() async {
    _arrangements = await _list(_arrangementPath);
    if (_parent) return;
    _memberships = await _list('/driver-memberships/me');
    try {
      _profile = _Row.from(await _request('/driver-onboarding/me') as Map);
    } on ApiFailure catch (error) {
      if (error.statusCode != 404) rethrow;
      _profile = null;
    }
    if (_profile != null) {
      _vehicles = await _list('/marketplace/vehicles');
      _listings = await _list('/marketplace/service-listings/mine');
    }
  }

  Future<void> _run(Future<void> Function() action) async {
    if (_busy || !mounted) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await action();
    } on ApiFailure catch (error) {
      _message = error.message;
    } on FormatException {
      _message = 'Check the numbers and dates you entered.';
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _search() async {
    final query = Uri(
      queryParameters: {
        'pickup': _pickup.text.trim(),
        'destination': _destination.text.trim(),
        if (_min.text.isNotEmpty) 'min_fare': _min.text,
        if (_max.text.isNotEmpty) 'max_fare': _max.text,
      },
    ).query;
    _results = await _list('/marketplace/discovery?$query');
  }

  Widget _field(
    String label,
    TextEditingController controller, {
    bool number = false,
  }) => TextField(
    controller: controller,
    decoration: InputDecoration(labelText: label),
    keyboardType: number
        ? const TextInputType.numberWithOptions(decimal: true)
        : TextInputType.text,
  );

  Future<void> _requestRide(_Row row) async {
    final child = await showDialog<int>(
      context: context,
      builder: (context) => SimpleDialog(
        title: const Text('Choose a linked child'),
        children: [
          for (final child in widget.children!)
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, child['id'] as int),
              child: Text(child['name'].toString()),
            ),
        ],
      ),
    );
    if (!mounted || child == null) return;
    final form = await marketplaceForm(context, 'Request recurring transport', {
      'Pickup': row['pickup'].toString(),
      'Destination': row['destination'].toString(),
      'Start date (YYYY-MM-DD)': DateTime.now().toIso8601String().substring(
        0,
        10,
      ),
    });
    if (form == null) return;
    await _run(() async {
      await _request(_arrangementPath, 'POST', {
        'listing_id': row['id'],
        'passenger_id': child,
        'pickup': form['Pickup'],
        'destination': form['Destination'],
        'start_date': form['Start date (YYYY-MM-DD)'],
      });
      await _refresh();
    });
  }

  Future<void> _action(String path, String method, _Row data) => _run(() async {
    await _request(path, method, data);
    await _refresh();
    if (_parent && _results != null) await _search();
  });

  Future<void> _editProfile() async {
    final profile = _profile!;
    final form = await marketplaceForm(context, 'Driver verification profile', {
      'Phone': profile['phone']?.toString() ?? '',
      'Licence number': profile['license_number']?.toString() ?? '',
      'Licence expiry (YYYY-MM-DD)':
          profile['license_expiry']?.toString() ?? '',
      'Service area': profile['service_area']?.toString() ?? '',
    });
    if (form == null) return;
    await _run(() async {
      await _request('/driver-onboarding/me/profile', 'PATCH', {
        'phone': form['Phone'],
        'license_number': form['Licence number'],
        'license_expiry': form['Licence expiry (YYYY-MM-DD)'],
        'service_area': form['Service area'],
      });
      await _request('/driver-onboarding/me/submit', 'POST', {});
      await _refresh();
    });
  }

  Future<void> _addVehicle() async {
    final form = await marketplaceForm(context, 'Add vehicle', {
      'Plate': '',
      'Model': '',
      'Seats': '8',
    });
    if (form == null) return;
    await _run(() async {
      await _request('/marketplace/vehicles', 'POST', {
        'plate_number': form['Plate'],
        'model': form['Model'],
        'capacity': int.parse(form['Seats'] as String),
      });
      await _refresh();
    });
  }

  Future<void> _addListing([_Row? listing]) async {
    final vehicle = await showDialog<int>(
      context: context,
      builder: (context) => SimpleDialog(
        title: const Text('Choose vehicle'),
        children: [
          for (final row in _vehicles)
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, row['id'] as int),
              child: Text('${row['model']} · ${row['plate_number']}'),
            ),
        ],
      ),
    );
    if (!mounted || vehicle == null) return;
    final form = await marketplaceForm(
      context,
      listing == null ? 'Create listing' : 'Edit listing',
      {
        'Title': listing?['title']?.toString() ?? '',
        'Pickup': listing?['pickup_area']?.toString() ?? '',
        'Destination': listing?['destination_area']?.toString() ?? '',
        'One-way km': listing?['distance_km']?.toString() ?? '',
        'Available seats': listing?['available_seats']?.toString() ?? '1',
        'Days (Mon,Tue,...)':
            (listing?['service_days'] as List?)?.join(',') ??
            'Mon,Tue,Wed,Thu,Fri',
        'Departure (HH:MM)': listing?['departure_time']?.toString() ?? '07:00',
        'Monthly fare (PKR)': listing?['monthly_fare']?.toString() ?? '',
      },
    );
    if (form == null) return;
    await _run(() async {
      await _request(
        listing == null
            ? '/marketplace/service-listings'
            : '/marketplace/service-listings/${listing['id']}',
        listing == null ? 'POST' : 'PATCH',
        {
          'return_time': listing?['return_time'],
          'vehicle_id': vehicle,
          'title': form['Title'],
          'pickup_area': form['Pickup'],
          'destination_area': form['Destination'],
          'distance_km': double.parse(form['One-way km'] as String),
          'available_seats': int.parse(form['Available seats'] as String),
          'service_days': (form['Days (Mon,Tue,...)'] as String)
              .split(',')
              .map((day) => day.trim())
              .toList(),
          'departure_time': form['Departure (HH:MM)'],
          'monthly_fare': double.parse(form['Monthly fare (PKR)'] as String),
        },
      );
      await _refresh();
    });
  }

  Future<void> _fare() async {
    final form = await marketplaceForm(context, 'Estimate monthly fare', {
      'One-way km': '',
      'Days per week': '5',
    });
    if (form == null) return;
    await _run(() async {
      final result =
          await _request('/marketplace/fare-recommendation', 'POST', {
                'distance_km': double.parse(form['One-way km'] as String),
                'service_days_per_week': int.parse(
                  form['Days per week'] as String,
                ),
              })
              as Map;
      _message =
          'Advisory estimate: PKR ${result['recommended_monthly_fare']} per month.';
    });
  }

  Widget _button(String label, VoidCallback action) =>
      OutlinedButton(onPressed: _busy ? null : action, child: Text(label));

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Text(
        _parent ? 'Find recurring transport' : 'Driver marketplace',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      if (_busy) const LinearProgressIndicator(),
      if (_message != null) Text(_message!),
      if (_parent) ...[
        _field('Pickup', _pickup),
        _field('Destination', _destination),
        _field('Minimum monthly fare', _min, number: true),
        _field('Maximum monthly fare', _max, number: true),
        FilledButton(
          onPressed: _busy ? null : () => _run(_search),
          child: const Text('Search'),
        ),
        if (_results?.isEmpty ?? false)
          const Text('No matching transport available.'),
        for (final row in _results ?? <_Row>[])
          Card(
            child: ListTile(
              title: Text(
                '${row['title']} · ${row['provider_name']} (verified)',
              ),
              subtitle: Text(
                '${row['pickup']} → ${row['destination']}\n'
                '${row['vehicle_model']} · ${row['available_seats']} seats\n'
                '${(row['service_days'] as List).join(', ')} · ${row['departure_time']}'
                '${row['return_time'] == null ? '' : ' / ${row['return_time']}'}\n'
                'PKR ${row['monthly_fare']} per month',
              ),
              trailing: TextButton(
                onPressed: _busy || widget.children!.isEmpty
                    ? null
                    : () => _requestRide(row),
                child: const Text('Request'),
              ),
            ),
          ),
        if (widget.children!.isEmpty)
          const Text('Link a child before requesting transport.'),
      ] else ...[
        if (_profile != null) ...[
          Text('Verification: ${_profile!['status']}'),
          if (_profile!['review_reason'] != null)
            Text(_profile!['review_reason'].toString()),
          if (['profile_incomplete', 'rejected'].contains(_profile!['status']))
            _button('Edit profile and submit for review', _editProfile),
          _button('Add vehicle', _addVehicle),
          for (final row in _vehicles)
            Text(
              '${row['model']} · ${row['plate_number']} · ${row['capacity']} seats',
            ),
          if (_vehicles.isNotEmpty) _button('Create listing', _addListing),
          _button('Estimate monthly fare', _fare),
          for (final row in _listings)
            _button('Edit ${row['title']}', () => _addListing(row)),
          for (final row in _listings)
            _button(
              '${row['title']} · ${row['status']}',
              () => _action(
                '/marketplace/service-listings/${row['id']}/status',
                'PATCH',
                {'status': row['status'] == 'active' ? 'inactive' : 'active'},
              ),
            ),
        ],
        const Text('Organization memberships'),
        for (final row in _memberships) ...[
          Text('${row['organization_name']} · ${row['status']}'),
          if (row['status'] == 'invited')
            Wrap(
              children: [
                for (final accept in [true, false])
                  _button(
                    accept ? 'Accept invitation' : 'Decline invitation',
                    () => _action(
                      '/driver-memberships/me/${row['id']}/respond',
                      'POST',
                      {'accept': accept},
                    ),
                  ),
              ],
            ),
        ],
      ],
      const SizedBox(height: 12),
      Text(
        _parent
            ? 'My transport arrangements'
            : 'Recurring requests and active arrangements',
        style: Theme.of(context).textTheme.titleLarge,
      ),
      _button('Refresh arrangements', _refreshPanel),
      if (_arrangements.isEmpty) const Text('No arrangements yet.'),
      for (final row in _arrangements)
        Card(
          child: ListTile(
            title: Text('${row['title']} · ${row['status']}'),
            subtitle: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${row['pickup']} → ${row['destination']} · ${row['start_date']}',
                ),
                if (row['passenger_name'] != null)
                  Text(row['passenger_name'].toString()),
                Wrap(
                  children: [
                    if (!_parent && row['status'] == 'pending')
                      for (final status in ['accepted', 'rejected'])
                        _button(
                          status == 'accepted' ? 'Accept' : 'Reject',
                          () => _action(
                            '$_arrangementPath/${row['id']}',
                            'PATCH',
                            {'status': status},
                          ),
                        ),
                    if (row['status'] == 'accepted' ||
                        (_parent && row['status'] == 'pending'))
                      _button(
                        'Cancel',
                        () => _action(
                          '$_arrangementPath/${row['id']}',
                          'PATCH',
                          {'status': 'cancelled'},
                        ),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
    ],
  );

  void _refreshPanel() {
    _run(() async {
      await _refresh();
      if (_results != null) await _search();
    });
  }
}

class StudentTransportPanel extends StatefulWidget {
  const StudentTransportPanel({super.key, required this.api});
  final ApiClient api;

  @override
  State<StudentTransportPanel> createState() => _StudentTransportPanelState();
}

class _StudentTransportPanelState extends State<StudentTransportPanel> {
  late Future<List<dynamic>> _arrangements;

  Future<List<dynamic>> _load() async =>
      (await widget.api.request('/marketplace/arrangements/student')).data
          as List;

  @override
  void initState() {
    super.initState();
    _arrangements = _load();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<dynamic>>(
    future: _arrangements,
    builder: (context, snapshot) => Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Assigned recurring transport',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        if (snapshot.connectionState == ConnectionState.waiting)
          const LinearProgressIndicator(),
        if (snapshot.hasError) Text(snapshot.error.toString()),
        if (snapshot.data?.isEmpty ?? false)
          const Text('No recurring transport assigned.'),
        for (final row in snapshot.data ?? [])
          Card(
            child: ListTile(
              title: Text(row['title'].toString()),
              subtitle: Text(
                '${row['pickup']} → ${row['destination']} · from ${row['start_date']}\n'
                '${row['provider_name'] ?? 'Provider unavailable'} · ${row['vehicle_model'] ?? 'Vehicle unavailable'}\n'
                '${(row['service_days'] as List).join(', ')} · ${row['departure_time']}',
              ),
            ),
          ),
        TextButton(
          onPressed: () => setState(() => _arrangements = _load()),
          child: const Text('Refresh assigned transport'),
        ),
      ],
    ),
  );
}
