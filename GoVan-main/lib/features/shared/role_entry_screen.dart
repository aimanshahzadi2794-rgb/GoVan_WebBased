import 'package:flutter/material.dart';
import '../../app/theme/auth_theme.dart';
import '../../app/widgets/auth/auth_button.dart';
import '../../app/widgets/auth/auth_field.dart';
import '../../app/widgets/auth/auth_scaffold.dart';
import 'auth/forgot_password_screen.dart';
import 'api_auth.dart';
import 'design_system.dart';
import 'models.dart';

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
  UserRole _signupRole = UserRole.student;

  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _confirmPassword = TextEditingController();
  final _loginForm = GlobalKey<FormState>();
  final _signupForm = GlobalKey<FormState>();

  bool _institutional = false;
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
    });
    if (next == _EntryMode.signup) _institutional = false;
  }

  Future<void> _loadOrganizations() async {
    setState(() => _organizationsLoading = true);
    try {
      final organizations = await _auth.organizationOptions();
      if (!mounted) return;
      setState(() {
        _organizations = organizations;
        if (_selectedOrganizationId == null && organizations.isNotEmpty) {
          _selectedOrganizationId = organizations.first['id'] as int;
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
        role: _apiRole(_signupRole),
        organizationId: organizationId,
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

  String _apiRole(UserRole role) => switch (role) {
    UserRole.student => 'passenger',
    UserRole.guardian => 'guardian',
    UserRole.driver => 'driver',
  };

  IconData _icon(UserRole role) => switch (role) {
    UserRole.student => Icons.school_rounded,
    UserRole.guardian => Icons.family_restroom_rounded,
    UserRole.driver => Icons.directions_bus_filled_rounded,
  };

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
      child: AnimatedSwitcher(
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
        const Icon(Icons.route_rounded, size: 52, color: AuthColors.primary),
        const SizedBox(height: 12),
        Text(
          'One platform for school journeys',
          textAlign: TextAlign.center,
          style: AuthText.label.copyWith(fontSize: 16),
        ),
        const SizedBox(height: 8),
        Text(
          'Find transport, coordinate rides and stay informed.',
          textAlign: TextAlign.center,
          style: AuthText.subtitle,
        ),
        const SizedBox(height: 24),
        AuthButton(
          label: 'Sign in',
          onPressed: () => _switchMode(_EntryMode.login),
        ),
        const SizedBox(height: 12),
        AuthButton(
          label: 'Create account',
          outlined: true,
          onPressed: () => _switchMode(_EntryMode.signup),
        ),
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

  void _joinOrganization(UserRole role) {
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
    VoidCallback action,
  ) => Material(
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
                color: const Color(0xFFE1F4F3),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: AuthColors.primary),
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
            _guardianAccount,
          ),
          const SizedBox(height: 10),
          _roleOption(
            'Student',
            'Join your school or institution.',
            Icons.school_rounded,
            () => _joinOrganization(UserRole.student),
          ),
          const SizedBox(height: 10),
          _roleOption(
            'Driver',
            'Register as an independent transport provider.',
            Icons.directions_bus_rounded,
            () => _driverAccount(false),
          ),
          TextButton(
            onPressed: () => _driverAccount(true),
            child: const Text('Verify driver email'),
          ),
          TextButton(
            onPressed: () => _joinOrganization(UserRole.guardian),
            child: const Text('Join an organization'),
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
              Text('I am a', style: AuthText.label),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final role in UserRole.values)
                    _RoleChip(
                      icon: _icon(role),
                      label: switch (role) {
                        UserRole.student => 'Student',
                        UserRole.guardian => 'Guardian',
                        UserRole.driver => 'Driver',
                      },
                      selected: _signupRole == role,
                      onTap: () => setState(() => _signupRole = role),
                    ),
                ],
              ),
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
                initialValue: _selectedOrganizationId,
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

class _RoleChip extends StatelessWidget {
  const _RoleChip({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    borderRadius: BorderRadius.circular(50),
    child: AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: selected ? AuthColors.primary : Colors.white,
        borderRadius: BorderRadius.circular(50),
        border: Border.all(
          color: selected ? AuthColors.primary : AuthColors.fieldBorder,
        ),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            icon,
            size: 16,
            color: selected ? Colors.white : AuthColors.primary,
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: AuthText.label.copyWith(
              color: selected ? Colors.white : AuthColors.heading,
            ),
          ),
        ],
      ),
    ),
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
