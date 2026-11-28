import 'package:flutter/material.dart';
import 'design_system.dart';
import 'models.dart';
import 'api_auth.dart';

class RoleEntryScreen extends StatefulWidget {
  const RoleEntryScreen({super.key, this.startupError});
  final String? startupError;
  @override
  State<RoleEntryScreen> createState() => _RoleEntryScreenState();
}

class _RoleEntryScreenState extends State<RoleEntryScreen> {
  UserRole? _role;
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _form = GlobalKey<FormState>();
  bool _showLogin = false, _obscure = true;
  bool _loading = false;
  bool _demoMode = false;
  String? _error;

  Future<void> _login() async {
    if (_loading || !_form.currentState!.validate()) return;
    setState(() { _loading = true; _error = null; });
    try {
      final user = await authService.login(_email.text.trim(), _password.text);
      if (!mounted) return;
      final destination = destinationForRole(user.role);
      if (destination == null) { setState(() => _error = 'This management account must use the GoVan management portal.'); return; }
      Navigator.pushNamedAndRemoveUntil(context, switch(destination) { MobileDestination.student => '/student', MobileDestination.guardian => '/guardian', MobileDestination.driver => '/driver' }, (r) => false);
    } on ApiFailure catch (e) { if (mounted) setState(() => _error = e.message); }
    finally { if (mounted) setState(() => _loading = false); }
  }

  String _label(UserRole role) => switch (role) {
    UserRole.student => 'Student / Passenger',
    UserRole.guardian => 'Parent / Guardian',
    UserRole.driver => 'Driver',
  };
  IconData _icon(UserRole role) => switch (role) {
    UserRole.student => Icons.school_rounded,
    UserRole.guardian => Icons.family_restroom_rounded,
    UserRole.driver => Icons.directions_bus_filled_rounded,
  };
  String _route(UserRole role) => switch (role) {
    UserRole.student => '/student',
    UserRole.guardian => '/guardian',
    UserRole.driver => '/driver',
  };

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 520),
          child: ListView(
            padding: const EdgeInsets.fromLTRB(22, 22, 22, 30),
            children: [
              const DemoBanner(),
              if (widget.startupError != null) Card(color: Colors.orange.shade50, child: Padding(padding: const EdgeInsets.all(12), child: Column(children: [Text('Saved session could not be checked: ${widget.startupError}'), TextButton(onPressed: () => Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => const RoleEntryScreen())), child: const Text('Continue to sign in'))]))),
              const SizedBox(height: 34),
              Container(
                width: 58,
                height: 58,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: GoVanColors.navy,
                  borderRadius: BorderRadius.circular(18),
                ),
                child: const Icon(
                  Icons.route_rounded,
                  color: Colors.white,
                  size: 30,
                ),
              ),
              const SizedBox(height: 20),
              Text(
                    _showLogin
                    ? 'Welcome back'
                    : 'Move through your day\nwith confidence.',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              const SizedBox(height: 9),
              Text(
                _showLogin
                    ? 'Sign in with your GoVan account. Your workspace follows your account role.'
                    : 'School transport coordination for families, students and drivers.',
                style: Theme.of(
                  context,
                ).textTheme.bodyMedium?.copyWith(color: GoVanColors.muted),
              ),
              const SizedBox(height: 26),
              if (!_showLogin) ...[
                FilledButton(onPressed: () => setState(() => _showLogin = true), child: const Text('Sign in with GoVan')),
                const SizedBox(height: 10),
                OutlinedButton(onPressed: () => setState(() { _demoMode = true; _role = UserRole.student; }), child: const Text('Enter Demo Mode')),
                if (_demoMode) ...[
                const Text(
                  'CONTINUE AS',
                  style: TextStyle(
                    color: GoVanColors.muted,
                    fontSize: 11,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 1.1,
                  ),
                ),
                const SizedBox(height: 12),
                for (final role in UserRole.values)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: _RoleTile(
                      icon: _icon(role),
                      title: _label(role),
                      selected: role == _role,
                      onTap: () => setState(() => _role = role),
                    ),
                  ),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: _role == null
                      ? null
                      : () => Navigator.pushNamedAndRemoveUntil(context, _route(_role!), (r) => false),
                  child: const Text('Open demo workspace'),
                ),
                ],
              ] else ...[
                Row(
                  children: [
                    IconButton(
                      onPressed: () => setState(() => _showLogin = false),
                      icon: const Icon(Icons.arrow_back),
                    ),
                    Text(
                      'GoVan account',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Form(
                  key: _form,
                  child: Column(
                    children: [
                      TextFormField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        decoration: const InputDecoration(
                          labelText: 'Email address',
                          prefixIcon: Icon(Icons.mail_outline),
                        ),
                        validator: (v) => v == null || !v.contains('@')
                            ? 'Enter a valid email address'
                            : null,
                      ),
                      const SizedBox(height: 13),
                      TextFormField(
                        controller: _password,
                        obscureText: _obscure,
                        decoration: InputDecoration(
                          labelText: 'Password',
                          prefixIcon: const Icon(Icons.lock_outline),
                          suffixIcon: IconButton(
                            onPressed: () =>
                                setState(() => _obscure = !_obscure),
                            icon: Icon(
                              _obscure
                                  ? Icons.visibility_outlined
                                  : Icons.visibility_off_outlined,
                            ),
                          ),
                        ),
                        validator: (v) => v == null || v.length < 6
                            ? 'Use at least 6 characters'
                            : null,
                      ),
                      const SizedBox(height: 18),
                      SizedBox(
                        width: double.infinity,
                        child: FilledButton(
                          onPressed: _loading ? null : _login,
                          child: _loading ? const CircularProgressIndicator() : const Text('Sign in'),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                if (_error != null) Text(_error!, style: const TextStyle(color: Colors.red)),
                const Text(
                  'Authentication is checked by GoVan. Demo Mode remains local.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: GoVanColors.muted, fontSize: 12),
                ),
              ],
              const SizedBox(height: 24),
              const Text(
                'GoVan coordinates school trips, booking requests and safe hand-offs.',
                style: TextStyle(color: GoVanColors.muted, fontSize: 12),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class _RoleTile extends StatelessWidget {
  const _RoleTile({
    required this.icon,
    required this.title,
    required this.selected,
    required this.onTap,
  });
  final IconData icon;
  final String title;
  final bool selected;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    borderRadius: BorderRadius.circular(17),
    child: Container(
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(17),
        border: Border.all(
          color: selected ? GoVanColors.teal : GoVanColors.line,
          width: selected ? 1.6 : 1,
        ),
      ),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: const Color(0xFFEAF4F5),
              borderRadius: BorderRadius.circular(13),
            ),
            child: Icon(icon, color: GoVanColors.navy),
          ),
          const SizedBox(width: 13),
          Expanded(
            child: Text(
              title,
              style: const TextStyle(
                fontWeight: FontWeight.w700,
                color: GoVanColors.ink,
              ),
            ),
          ),
          Icon(
            selected ? Icons.check_circle : Icons.arrow_forward_ios_rounded,
            size: selected ? 20 : 15,
            color: GoVanColors.teal,
          ),
        ],
      ),
    ),
  );
}
