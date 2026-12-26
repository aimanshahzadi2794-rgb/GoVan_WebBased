import 'package:flutter/material.dart';
import '../../app/theme/auth_theme.dart';
import '../../app/widgets/auth/auth_button.dart';
import '../../app/widgets/auth/auth_field.dart';
import '../../app/widgets/auth/auth_scaffold.dart';
import 'auth/forgot_password_screen.dart';
import 'api_auth.dart';
import 'design_system.dart';
import 'demo_role_home_screen.dart';
import 'models.dart';
import 'route_search_panel.dart';

enum _EntryMode { welcome, login, signup }

class RoleEntryScreen extends StatefulWidget {
  const RoleEntryScreen({super.key, this.startupError, this.auth});

  final String? startupError;
  final AuthService? auth;

  @override
  State<RoleEntryScreen> createState() => _RoleEntryScreenState();
}

class _RoleEntryScreenState extends State<RoleEntryScreen> {
  _EntryMode _mode = _EntryMode.welcome;

  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _confirmPassword = TextEditingController();
  final _loginForm = GlobalKey<FormState>();
  final _signupForm = GlobalKey<FormState>();
  final _formSection = GlobalKey();

  bool _institutional = false;
  String _signupRole = 'passenger';
  bool _demoMode = false;
  bool _loading = false;
  bool _organizationsLoading = false;
  String? _error;
  String? _notice;
  List<Map<String, dynamic>> _organizations = [];
  int? _selectedOrganizationId;

  AuthService get _auth => widget.auth ?? authService;

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _password.dispose();
    _confirmPassword.dispose();
    super.dispose();
  }

  void _switchMode(_EntryMode next) {
    setState(() {
      _mode = next;
      _error = null;
      _notice = null;
      if (next == _EntryMode.signup) {
        _institutional = false;
        _signupRole = 'passenger';
      }
    });
  }

  Future<void> _loadOrganizations() async {
    setState(() => _organizationsLoading = true);
    try {
      final organizations = await _auth.organizationOptions();
      if (!mounted) return;
      setState(() {
        _organizations = organizations;
        if (!organizations.any(
          (item) => item['id'] == _selectedOrganizationId,
        )) {
          _selectedOrganizationId = null;
        }
      });
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _organizationsLoading = false);
    }
  }

  Future<void> _login() async {
    if (_loading || !_loginForm.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final user = await _auth.login(_email.text.trim(), _password.text);
      if (!mounted) return;
      _goToUserWorkspace(user);
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _register() async {
    if (_loading || !_signupForm.currentState!.validate()) return;
    final organizationId = _selectedOrganizationId;
    if (organizationId == null) {
      setState(
        () => _error = 'Select an organization before requesting access.',
      );
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await _auth.requestOrganizationMembership(
        name: _name.text.trim(),
        email: _email.text.trim(),
        password: _password.text,
        organizationId: organizationId,
        role: _signupRole,
      );
      if (!mounted) return;
      setState(() {
        _mode = _EntryMode.login;
        _password.clear();
        _confirmPassword.clear();
        _notice =
            'Request sent. You can sign in after the organization admin approves it.';
      });
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _goToUserWorkspace(MobileUser user) {
    final destination = destinationForRole(user.role);
    if (destination == null) {
      setState(
        () => _error =
            'This management account must use the GoVan management portal.',
      );
      return;
    }
    Navigator.pushNamedAndRemoveUntil(context, switch (destination) {
      MobileDestination.student => '/student',
      MobileDestination.guardian => '/guardian',
      MobileDestination.driver => '/driver',
    }, (r) => false);
  }

  void _openDemoWorkspace(UserRole role) {
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(builder: (_) => DemoRoleHomeScreen(role: role)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final (title, subtitle) = switch (_mode) {
      _EntryMode.welcome => (
        'Move through your day\nwith confidence.',
        'School transport coordination for families, students and drivers.',
      ),
      _EntryMode.login => (
        'Welcome back.',
        'Sign in to your GoVan account to continue.',
      ),
      _EntryMode.signup => (
        'Create your account.',
        'Choose how you use GoVan.',
      ),
    };

    return AuthScaffold(
      title: title,
      subtitle: subtitle,
      leadContent: RouteSearchPanel(
        api: _auth.api,
        onChooseOrganization: (id, role) {
          setState(() {
            _selectedOrganizationId = id;
            _mode = _EntryMode.signup;
            _institutional = true;
            _signupRole = role;
            _error = null;
            _notice = null;
          });
          _loadOrganizations();
          WidgetsBinding.instance.addPostFrameCallback((_) {
            final formContext = _formSection.currentContext;
            if (mounted && formContext != null) {
              Scrollable.ensureVisible(
                formContext,
                duration: const Duration(milliseconds: 300),
              );
            }
          });
        },
      ),
      onBack: _mode == _EntryMode.welcome
          ? null
          : () => _switchMode(_EntryMode.welcome),
      topBanner: Column(
        children: [
          if (widget.startupError != null)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: _errorBanner(widget.startupError!),
            ),
        ],
      ),
      footer: _buildFooter(),
      child: Column(
        key: _formSection,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 300),
            switchInCurve: Curves.easeOutCubic,
            switchOutCurve: Curves.easeIn,
            transitionBuilder: (child, anim) => FadeTransition(
              opacity: anim,
              child: SlideTransition(
                position: Tween(
                  begin: const Offset(0, 0.04),
                  end: Offset.zero,
                ).animate(anim),
                child: child,
              ),
            ),
            child: switch (_mode) {
              _EntryMode.welcome => _buildWelcomeActions(),
              _EntryMode.login => _buildLoginForm(),
              _EntryMode.signup => _buildSignupForm(),
            },
          ),
        ],
      ),
    );
  }

  Future<Map<String, dynamic>?> _authForm(
    BuildContext context,
    String title,
    Map<String, String> fields, {
    Set<String> secrets = const {},
  }) => Navigator.of(context).push<Map<String, dynamic>>(
    MaterialPageRoute(
      builder: (_) =>
          _RegistrationForm(title: title, fields: fields, secrets: secrets),
    ),
  );

  Future<void> _driverAccount(bool verify) async {
    final form = await _authForm(
      context,
      verify ? 'Verify driver email' : 'Independent driver registration',
      verify
          ? {'Verification link or token': ''}
          : {'Full name': '', 'Email': '', 'Password': '', 'Phone': ''},
      secrets: {'Password', 'Verification link or token'},
    );
    if (form == null || !mounted) return;
    String message;
    try {
      final raw = form['Verification link or token'] as String?;
      final token = raw == null
          ? null
          : Uri.tryParse(raw)?.queryParameters['driver_token'] ?? raw;
      final response = await _auth.api.request(
        verify
            ? '/driver-onboarding/verify-email'
            : '/driver-onboarding/register',
        method: 'POST',
        data: verify
            ? {'token': token}
            : {
                'name': form['Full name'],
                'email': form['Email'],
                'password': form['Password'],
                'phone': form['Phone'],
              },
      );
      message = verify
          ? 'Email verified. Sign in to continue.'
          : response.data['message'].toString();
    } on ApiFailure catch (error) {
      message = error.message;
    }
    if (!mounted) return;
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  Widget _buildWelcomeActions() {
    return Column(
      key: const ValueKey('welcome'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Get started', style: AuthText.title.copyWith(fontSize: 19)),
        const SizedBox(height: 14),
        AuthButton(
          label: 'Sign in',
          icon: Icons.login_rounded,
          onPressed: () => _switchMode(_EntryMode.login),
        ),
        const SizedBox(height: 12),
        AuthButton(
          label: 'Create account',
          icon: Icons.person_add_alt_1_rounded,
          outlined: true,
          onPressed: () => _switchMode(_EntryMode.signup),
        ),
        const SizedBox(height: 8),
        TextButton.icon(
          onPressed: () => setState(() => _demoMode = !_demoMode),
          icon: Icon(
            _demoMode ? Icons.expand_less_rounded : Icons.explore_rounded,
          ),
          label: Text(_demoMode ? 'Hide demo workspaces' : 'Explore demo data'),
        ),
        if (_demoMode) ...[
          const SizedBox(height: 8),
          _roleOption(
            'Student demo',
            'Routes, bookings and trip updates.',
            Icons.school_rounded,
            () => _openDemoWorkspace(UserRole.student),
          ),
          const SizedBox(height: 8),
          _roleOption(
            'Parent / Guardian demo',
            'Children, trip tracking and notifications.',
            Icons.family_restroom_rounded,
            () => _openDemoWorkspace(UserRole.guardian),
          ),
          const SizedBox(height: 8),
          _roleOption(
            'Driver demo',
            'Today’s trip, passengers and safety tools.',
            Icons.directions_bus_rounded,
            () => _openDemoWorkspace(UserRole.driver),
          ),
        ],
      ],
    );
  }

  Widget _buildLoginForm() {
    return Column(
      key: const ValueKey('login'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Form(
          key: _loginForm,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              AuthField(
                controller: _email,
                label: 'Email address',
                hint: 'you@example.com',
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.email],
                validator: _validateEmail,
              ),
              const SizedBox(height: 16),
              AuthField(
                controller: _password,
                label: 'Password',
                hint: 'Enter your password',
                isPassword: true,
                textInputAction: TextInputAction.done,
                autofillHints: const [AutofillHints.password],
                onFieldSubmitted: (_) => _login(),
                validator: (v) => v == null || v.length < 6
                    ? 'Use at least 6 characters'
                    : null,
              ),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: _loading
                      ? null
                      : () => Navigator.push(
                          context,
                          MaterialPageRoute<void>(
                            builder: (_) => ForgotPasswordScreen(
                              initialEmail: _email.text.trim(),
                            ),
                          ),
                        ),
                  child: Text('Forgot password?', style: AuthText.link),
                ),
              ),
              const SizedBox(height: 4),
              AuthButton(
                label: 'Log in',
                isLoading: _loading,
                onPressed: _login,
              ),
              if (_notice != null) ...[
                const SizedBox(height: 14),
                _inlineNotice(_notice!),
              ],
              if (_error != null) ...[
                const SizedBox(height: 14),
                _inlineError(_error!),
              ],
            ],
          ),
        ),
        const SizedBox(height: 18),
        _switchRow(
          "Don't have an account? ",
          'Sign up',
          () => _switchMode(_EntryMode.signup),
        ),
      ],
    );
  }

  void _joinOrganization(String role) {
    setState(() {
      _institutional = true;
      _signupRole = role;
    });
    _loadOrganizations();
  }

  Future<void> _guardianAccount() async {
    final form = await _authForm(context, 'Parent / Guardian registration', {
      'Email': '',
    });
    if (form == null || !mounted) return;
    String message;
    try {
      final response = await _auth.api.request(
        '/guardian-onboarding/request',
        method: 'POST',
        data: {'email': form['Email']},
      );
      message = response.data['message'] as String;
    } on ApiFailure catch (error) {
      message = error.message;
    }
    if (mounted) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(message)));
    }
  }

  Widget _roleOption(
    String title,
    String detail,
    IconData icon,
    VoidCallback action, {
    Color accent = AuthColors.primary,
    Color tint = const Color(0xFFE0F2FF),
  }) => Material(
    color: AuthColors.field,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: const BorderSide(color: AuthColors.fieldBorder),
    ),
    child: InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: action,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(11),
              decoration: BoxDecoration(
                color: tint,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: accent),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: AuthText.label.copyWith(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(detail, style: AuthText.caption),
                ],
              ),
            ),
            const Icon(Icons.chevron_right_rounded, color: AuthColors.primary),
          ],
        ),
      ),
    ),
  );

  Widget _buildSignupForm() {
    if (!_institutional) {
      return Column(
        key: const ValueKey('signup-role'),
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _roleOption(
            'Parent / Guardian',
            'Find and monitor transport for your child.',
            Icons.family_restroom_rounded,
            () => _joinOrganization('guardian'),
            accent: const Color(0xFF007F86),
            tint: const Color(0xFFDDF4F1),
          ),
          const SizedBox(height: 10),
          _roleOption(
            'Student',
            'Join your school or institution.',
            Icons.school_rounded,
            () => _joinOrganization('passenger'),
            accent: const Color(0xFF3D65C5),
            tint: const Color(0xFFE2E9FF),
          ),
          const SizedBox(height: 10),
          _roleOption(
            'Driver',
            'Request access to an organization as a driver.',
            Icons.directions_bus_rounded,
            () => _joinOrganization('driver'),
            accent: const Color(0xFF9B6511),
            tint: const Color(0xFFFFEBC4),
          ),
          TextButton(
            onPressed: _guardianAccount,
            child: const Text('Independent guardian signup'),
          ),
          TextButton(
            onPressed: () => _driverAccount(false),
            child: const Text('Independent driver signup'),
          ),
          TextButton(
            onPressed: () => _driverAccount(true),
            child: const Text('Verify driver email'),
          ),
        ],
      );
    }
    return Column(
      key: const ValueKey('signup'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Form(
          key: _signupForm,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(switch (_signupRole) {
                'guardian' => 'Parent / guardian organization signup',
                'driver' => 'Driver organization signup',
                _ => 'Student organization signup',
              }, style: AuthText.label),
              const SizedBox(height: 18),
              AuthField(
                controller: _name,
                label: 'Full name',
                hint: 'Your full name',
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.name],
                validator: (v) => v == null || v.trim().length < 2
                    ? 'Enter your full name'
                    : null,
              ),
              const SizedBox(height: 16),
              AuthField(
                controller: _email,
                label: 'Email address',
                hint: 'you@example.com',
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.email],
                validator: _validateEmail,
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<int>(
                key: ValueKey(
                  _organizations.any(
                        (item) => item['id'] == _selectedOrganizationId,
                      )
                      ? _selectedOrganizationId
                      : null,
                ),
                initialValue:
                    _organizations.any(
                      (item) => item['id'] == _selectedOrganizationId,
                    )
                    ? _selectedOrganizationId
                    : null,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Organization'),
                hint: Text(
                  _organizationsLoading
                      ? 'Loading organizations...'
                      : 'Select your organization',
                ),
                items: _organizations
                    .map(
                      (organization) => DropdownMenuItem<int>(
                        value: organization['id'] as int,
                        child: Text(
                          organization['name'] as String,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    )
                    .toList(),
                onChanged: _organizationsLoading
                    ? null
                    : (value) =>
                          setState(() => _selectedOrganizationId = value),
                validator: (value) =>
                    value == null ? 'Select your organization' : null,
              ),
              if (!_organizationsLoading && _organizations.isEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    'No organizations are available yet.',
                    style: AuthText.caption,
                  ),
                ),
              const SizedBox(height: 16),
              AuthField(
                controller: _password,
                label: 'Password',
                hint: 'Minimum 8 characters',
                isPassword: true,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.newPassword],
                validator: (v) => v == null || v.length < 8
                    ? 'Use at least 8 characters'
                    : null,
              ),
              const SizedBox(height: 16),
              AuthField(
                controller: _confirmPassword,
                label: 'Confirm password',
                isPassword: true,
                textInputAction: TextInputAction.done,
                onFieldSubmitted: (_) => _register(),
                validator: (v) => v == null || v != _password.text
                    ? 'Passwords do not match'
                    : null,
              ),
              const SizedBox(height: 24),
              AuthButton(
                label: 'Request to join organization',
                isLoading: _loading || _organizationsLoading,
                onPressed: _organizations.isEmpty ? null : _register,
              ),
              if (_error != null) ...[
                const SizedBox(height: 14),
                _inlineError(_error!),
              ],
            ],
          ),
        ),
        const SizedBox(height: 18),
        _switchRow(
          'Already have an account? ',
          'Sign in',
          () => _switchMode(_EntryMode.login),
        ),
      ],
    );
  }

  Widget _switchRow(String text, String action, VoidCallback onTap) => Wrap(
    alignment: WrapAlignment.center,
    children: [
      Text(text, style: AuthText.caption.copyWith(fontSize: 13)),
      GestureDetector(
        onTap: _loading ? null : onTap,
        child: Text(action, style: AuthText.link),
      ),
    ],
  );

  Widget _inlineNotice(String message) => Container(
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: const Color(0xFFE7F8EF),
      borderRadius: BorderRadius.circular(12),
    ),
    child: Text(message, style: const TextStyle(color: Color(0xFF176B42))),
  );

  String? _validateEmail(String? v) {
    final trimmed = v?.trim() ?? '';
    if (trimmed.isEmpty || !trimmed.contains('@') || !trimmed.contains('.')) {
      return 'Enter a valid email address';
    }
    return null;
  }

  Widget _inlineError(String message) => Container(
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: AuthColors.error.withValues(alpha: .08),
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: AuthColors.error.withValues(alpha: .25)),
    ),
    child: Row(
      children: [
        const Icon(
          Icons.error_outline_rounded,
          color: AuthColors.error,
          size: 18,
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            message,
            style: const TextStyle(
              color: AuthColors.error,
              fontSize: 13,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _errorBanner(String message) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: GoVanColors.amberSurface,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: GoVanColors.amber.withValues(alpha: .35)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Row(
          children: [
            Icon(
              Icons.warning_amber_rounded,
              color: GoVanColors.amber,
              size: 18,
            ),
            SizedBox(width: 8),
            Expanded(
              child: Text(
                'Saved session could not be checked',
                style: TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 13,
                  color: GoVanColors.ink,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
          message,
          style: const TextStyle(fontSize: 12, color: GoVanColors.muted),
        ),
        const SizedBox(height: 8),
        TextButton(
          onPressed: () => Navigator.pushReplacement(
            context,
            MaterialPageRoute(builder: (_) => const RoleEntryScreen()),
          ),
          child: Text('Continue to sign in', style: AuthText.link),
        ),
      ],
    ),
  );

  Widget _buildFooter() => Row(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      const Icon(Icons.shield_outlined, size: 14, color: AuthColors.body),
      const SizedBox(width: 6),
      Flexible(
        child: Text(
          'GoVan coordinates school trips, booking requests and safe hand-offs.',
          textAlign: TextAlign.center,
          style: AuthText.caption.copyWith(fontSize: 11),
        ),
      ),
    ],
  );
}

class _RegistrationForm extends StatefulWidget {
  const _RegistrationForm({
    required this.title,
    required this.fields,
    required this.secrets,
  });
  final String title;
  final Map<String, String> fields;
  final Set<String> secrets;
  @override
  State<_RegistrationForm> createState() => _RegistrationFormState();
}

class _RegistrationFormState extends State<_RegistrationForm> {
  final _key = GlobalKey<FormState>();
  late final Map<String, TextEditingController> _controllers = widget.fields
      .map((key, value) => MapEntry(key, TextEditingController(text: value)));
  @override
  void dispose() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  void _submit() {
    if (!_key.currentState!.validate()) return;
    Navigator.pop(
      context,
      _controllers.map<String, dynamic>(
        (key, controller) => MapEntry(
          key,
          widget.secrets.contains(key)
              ? controller.text
              : controller.text.trim(),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => AuthScaffold(
    title: widget.title,
    subtitle: 'Enter your details to continue with GoVan.',
    onBack: () => Navigator.maybePop(context),
    child: Form(
      key: _key,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final entry in _controllers.entries) ...[
            AuthField(
              controller: entry.value,
              label: entry.key,
              isPassword: widget.secrets.contains(entry.key),
              keyboardType: entry.key == 'Email'
                  ? TextInputType.emailAddress
                  : entry.key == 'Phone'
                  ? TextInputType.phone
                  : TextInputType.text,
              validator: (value) =>
                  value == null || value.trim().isEmpty ? 'Required' : null,
            ),
            const SizedBox(height: 16),
          ],
          AuthButton(label: 'Continue', onPressed: _submit),
        ],
      ),
    ),
  );
}
