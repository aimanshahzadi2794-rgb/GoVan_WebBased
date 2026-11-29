import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import '../../app/theme/auth_theme.dart';
import '../../app/widgets/auth/auth_button.dart';
import '../../app/widgets/auth/auth_field.dart';
import '../../app/widgets/auth/auth_scaffold.dart';
import '../../app/widgets/auth/social_auth.dart';
import 'auth/forgot_password_screen.dart';
import 'auth/phone_screen.dart';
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
  UserRole? _demoRole;
  UserRole _signupRole = UserRole.student;

  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _confirmPassword = TextEditingController();
  final _loginForm = GlobalKey<FormState>();
  final _signupForm = GlobalKey<FormState>();

  bool _loading = false;
  bool _demoMode = false;
  String? _error;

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
    });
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
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final user = await _auth.register(
        name: _name.text.trim(),
        email: _email.text.trim(),
        password: _password.text,
        role: _apiRole(_signupRole),
      );
      if (!mounted) return;
      _goToUserWorkspace(user);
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

  String _subtitle(UserRole role) => switch (role) {
    UserRole.student => 'Book rides and track your school trips',
    UserRole.guardian => 'Monitor your children\'s safe journeys',
    UserRole.driver => 'Manage trips, attendance & routes',
  };

  String _route(UserRole role) => switch (role) {
    UserRole.student => '/student',
    UserRole.guardian => '/guardian',
    UserRole.driver => '/driver',
  };

  @override
  Widget build(BuildContext context) {
    final (title, subtitle) = switch (_mode) {
      _EntryMode.welcome => (
        'Move through your day\nwith confidence.',
        'School transport coordination for families, students and drivers.',
      ),
      _EntryMode.login => (
        'Welcome Back',
        'Sign in to access all the smart features',
      ),
      _EntryMode.signup => (
        'Create Your Account',
        'Join GoVan as a student, guardian, or driver',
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
          const DemoBanner(),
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

  void _socialTap(String provider) =>
      showDemoMessage(context, '$provider sign-in is coming soon.');

  Widget _buildWelcomeActions() {
    return Column(
      key: const ValueKey('welcome'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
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
        const SizedBox(height: 12),
        AuthButton(
          label: 'Enter Demo Mode',
          icon: Icons.play_circle_outline_rounded,
          outlined: true,
          onPressed: () => setState(() {
            _demoMode = true;
            _demoRole = UserRole.student;
          }),
        ),
        if (_demoMode) ...[
          const SizedBox(height: 28),
          Text('CONTINUE AS', style: AuthText.caption.copyWith(
            fontWeight: FontWeight.w700,
            letterSpacing: 1.1,
          )),
          const SizedBox(height: 12),
          for (var i = 0; i < UserRole.values.length; i++)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child:
                  _RoleTile(
                        icon: _icon(UserRole.values[i]),
                        title: _label(UserRole.values[i]),
                        subtitle: _subtitle(UserRole.values[i]),
                        selected: UserRole.values[i] == _demoRole,
                        onTap: () =>
                            setState(() => _demoRole = UserRole.values[i]),
                      )
                      .animate(delay: (80 * i).ms)
                      .fadeIn(duration: 280.ms)
                      .slideX(begin: 0.04, end: 0, duration: 280.ms),
            ),
          const SizedBox(height: 12),
          AuthButton(
            label: 'Open demo workspace',
            icon: Icons.arrow_forward_rounded,
            onPressed: _demoRole == null
                ? null
                : () => Navigator.pushNamedAndRemoveUntil(
                    context,
                    _route(_demoRole!),
                    (r) => false,
                  ),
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
                hint: 'name@school.edu',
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
              if (_error != null) ...[
                const SizedBox(height: 14),
                _inlineError(_error!),
              ],
            ],
          ),
        ),
        const SizedBox(height: 22),
        const AuthOrDivider(),
        const SizedBox(height: 16),
        SocialAuthRow(onTap: _socialTap),
        const SizedBox(height: 16),
        AuthButton(
          label: 'Continue with phone number',
          icon: Icons.phone_iphone_rounded,
          outlined: true,
          onPressed: _loading
              ? null
              : () => Navigator.push(
                  context,
                  MaterialPageRoute<void>(builder: (_) => const PhoneScreen()),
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

  Widget _buildSignupForm() {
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
                hint: 'Ayesha Khan',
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
                hint: 'name@school.edu',
                keyboardType: TextInputType.emailAddress,
                textInputAction: TextInputAction.next,
                autofillHints: const [AutofillHints.email],
                validator: _validateEmail,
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
                label: 'Create account',
                isLoading: _loading,
                onPressed: _register,
              ),
              if (_error != null) ...[
                const SizedBox(height: 14),
                _inlineError(_error!),
              ],
            ],
          ),
        ),
        const SizedBox(height: 22),
        const AuthOrDivider(),
        const SizedBox(height: 16),
        SocialAuthRow(onTap: _socialTap),
        const SizedBox(height: 18),
        _switchRow(
          'Already have an account? ',
          'Sign in',
          () => _switchMode(_EntryMode.login),
        ),
      ],
    );
  }

  Widget _switchRow(String text, String action, VoidCallback onTap) => Row(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      Text(text, style: AuthText.caption.copyWith(fontSize: 13)),
      GestureDetector(
        onTap: _loading ? null : onTap,
        child: Text(action, style: AuthText.link),
      ),
    ],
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

class _RoleTile extends StatelessWidget {
  const _RoleTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.selected,
    required this.onTap,
  });
  final IconData icon;
  final String title;
  final String subtitle;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.transparent,
    child: InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(18),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: selected
              ? AuthColors.primary.withValues(alpha: .08)
              : Colors.white,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(
            color: selected ? AuthColors.primary : AuthColors.fieldBorder,
            width: selected ? 1.8 : 1,
          ),
        ),
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: AuthColors.primary.withValues(alpha: selected ? .14 : .08),
                borderRadius: BorderRadius.circular(14),
              ),
              child: Icon(icon, color: AuthColors.primary),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: AuthText.label.copyWith(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(subtitle, style: AuthText.caption),
                ],
              ),
            ),
            Icon(
              selected
                  ? Icons.check_circle_rounded
                  : Icons.arrow_forward_ios_rounded,
              size: selected ? 22 : 14,
              color: selected ? AuthColors.primary : AuthColors.body,
            ),
          ],
        ),
      ),
    ),
  );
}