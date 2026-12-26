import 'package:flutter/material.dart';

import '../../app/theme/auth_theme.dart';
import 'api_auth.dart';

class RouteSearchPanel extends StatefulWidget {
  const RouteSearchPanel({
    super.key,
    required this.api,
    this.onChooseOrganization,
  });
  final ApiClient api;
  final void Function(int organizationId, String role)? onChooseOrganization;

  @override
  State<RouteSearchPanel> createState() => _RouteSearchPanelState();
}

class _RouteSearchPanelState extends State<RouteSearchPanel> {
  final _pickup = TextEditingController();
  final _dropoff = TextEditingController();
  List<Map<String, dynamic>>? _results;
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _pickup.dispose();
    _dropoff.dispose();
    super.dispose();
  }

  Future<void> _search() async {
    final pickup = _pickup.text.trim();
    final dropoff = _dropoff.text.trim();
    if (pickup.length < 2 || dropoff.length < 2) {
      setState(() => _error = 'Enter both pickup and drop-off locations.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _results = null;
    });
    try {
      final path = Uri(
        path: '/route-discovery',
        queryParameters: {'pickup': pickup, 'dropoff': dropoff},
      ).toString();
      final response = await widget.api.request(path);
      final rows = (response.data as List)
          .map((row) => Map<String, dynamic>.from(row as Map))
          .toList();
      if (mounted) setState(() => _results = rows);
    } on ApiFailure catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Container(
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(24),
      border: Border.all(color: AuthColors.fieldBorder),
      boxShadow: const [
        BoxShadow(
          color: Color(0x180093E0),
          blurRadius: 20,
          offset: Offset(0, 8),
        ),
      ],
    ),
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [AuthColors.brandBlue, AuthColors.brandTeal],
                  ),
                  borderRadius: BorderRadius.circular(13),
                ),
                child: const Icon(
                  Icons.route_rounded,
                  color: Colors.white,
                  size: 24,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Find a route',
                      style: AuthText.title.copyWith(fontSize: 20),
                    ),
                    Text(
                      'Search before signing in or signing up.',
                      style: AuthText.caption,
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _pickup,
            maxLength: 160,
            decoration: _fieldDecoration(
              label: 'Pickup location',
              hint: 'Area or stop name',
              icon: Icons.trip_origin_rounded,
              accent: const Color(0xFF007F86),
              tint: const Color(0xFFDDF4F1),
            ),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _dropoff,
            maxLength: 160,
            decoration: _fieldDecoration(
              label: 'Drop-off location',
              hint: 'School, area or stop name',
              icon: Icons.location_on_rounded,
              accent: const Color(0xFF3D65C5),
              tint: const Color(0xFFE2E9FF),
            ),
          ),
          const SizedBox(height: 8),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(
                Icons.info_outline_rounded,
                size: 15,
                color: AuthColors.body,
              ),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  'Unrecognized places may be looked up with OpenStreetMap.',
                  style: AuthText.caption,
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          _SearchAction(busy: _busy, onPressed: _busy ? null : _search),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: Text(
                _error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ),
          if (_results != null && _results!.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 10),
              child: Text('No matching organization routes found.'),
            ),
          if (_results != null)
            for (final route in _results!)
              Container(
                margin: const EdgeInsets.only(top: 12),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AuthColors.field,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AuthColors.fieldBorder),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      route['organization_name'].toString(),
                      style: AuthText.label,
                    ),
                    Text(
                      route['route_name'].toString(),
                      style: AuthText.caption,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      '${_stopLabel(route, 'pickup')} → ${_stopLabel(route, 'dropoff')}',
                      style: AuthText.subtitle,
                    ),
                    if (route['valid_from'] != null ||
                        route['valid_to'] != null)
                      Text(
                        'Service dates: ${route['valid_from'] ?? 'Any start'} – ${route['valid_to'] ?? 'No end date'}',
                        style: AuthText.caption,
                      ),
                    if (route['upcoming'] == true)
                      Text('Upcoming route', style: AuthText.caption),
                    if (route['schedule_conflict'] == true)
                      Text(
                        'No operating days within these dates. The organization needs to update the schedule.',
                        style: AuthText.caption.copyWith(
                          color: AuthColors.error,
                        ),
                      ),
                    if (widget.onChooseOrganization != null &&
                        route['organization_id'] is int)
                      Wrap(
                        children: [
                          for (final option in const [
                            ('passenger', 'Student', Icons.school_outlined),
                            (
                              'guardian',
                              'Guardian',
                              Icons.family_restroom_rounded,
                            ),
                            ('driver', 'Driver', Icons.directions_bus_outlined),
                          ])
                            TextButton.icon(
                              onPressed: () => widget.onChooseOrganization!(
                                route['organization_id'] as int,
                                option.$1,
                              ),
                              icon: Icon(option.$3, size: 17),
                              label: Text(option.$2),
                            ),
                        ],
                      ),
                  ],
                ),
              ),
        ],
      ),
    ),
  );

  InputDecoration _fieldDecoration({
    required String label,
    required String hint,
    required IconData icon,
    required Color accent,
    required Color tint,
  }) => InputDecoration(
    filled: true,
    fillColor: AuthColors.field,
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: AuthColors.fieldBorder),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: const BorderSide(color: AuthColors.fieldBorder),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(15),
      borderSide: BorderSide(color: accent, width: 1.5),
    ),
    labelText: label,
    hintText: hint,
    counterText: '',
    prefixIcon: Padding(
      padding: const EdgeInsets.all(8),
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: tint,
          borderRadius: BorderRadius.circular(10),
        ),
        child: SizedBox(
          width: 32,
          height: 32,
          child: Icon(icon, color: accent, size: 19),
        ),
      ),
    ),
    prefixIconConstraints: const BoxConstraints(minWidth: 48, minHeight: 48),
  );

  String _stopLabel(Map<String, dynamic> route, String key) {
    final stop = route['${key}_stop'].toString();
    return route['${key}_match'] == 'nearby'
        ? '$stop (${route['${key}_distance_km']} km away)'
        : stop;
  }
}

class _SearchAction extends StatelessWidget {
  const _SearchAction({required this.busy, required this.onPressed});
  final bool busy;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.transparent,
    borderRadius: BorderRadius.circular(15),
    child: Ink(
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [AuthColors.primary, Color(0xFF009EAD)],
        ),
        borderRadius: BorderRadius.circular(15),
      ),
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(15),
        child: SizedBox(
          height: 48,
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (busy)
                const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              else
                const Icon(Icons.search_rounded, color: Colors.white, size: 21),
              const SizedBox(width: 8),
              Text(
                busy ? 'Searching…' : 'Search routes',
                style: AuthText.button.copyWith(color: Colors.white),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}
