import 'package:flutter/material.dart';
import '../../../app/theme/auth_theme.dart';
import '../../../app/widgets/auth/auth_button.dart';
import '../../../app/widgets/auth/auth_field.dart';
import '../../../app/widgets/auth/auth_scaffold.dart';
import '../api_auth.dart';
import 'auth_extras_service.dart';
import 'reset_password_screen.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key, this.initialEmail, this.service});
  final String? initialEmail;
  final AuthExtrasService? service;

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _form = GlobalKey<FormState>();
  late final _email = TextEditingController(text: widget.initialEmail);
  bool _loading = false;
  String? _error;

  AuthExtrasService get _service => widget.service ?? authExtras;

  @override
  void dispose() {
    _email.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    if (_loading || !_form.currentState!.validate()) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final email = _email.text.trim();
      await _service.requestPasswordReset(email);
      if (!mounted) return;
      await Navigator.push(
        context,
        MaterialPageRoute<void>(
          builder: (_) =>
              ResetPasswordScreen(email: email, service: widget.service),
        ),
      );
    } on ApiFailure catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AuthScaffold(
      title: 'Forgot Password?',
      subtitle: "Enter your email and we'll send you a code to reset it.",
      onBack: () => Navigator.maybePop(context),
      child: Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            AuthField(
              controller: _email,
              label: 'Email address',
              hint: 'example@gmail.com',
              keyboardType: TextInputType.emailAddress,
              textInputAction: TextInputAction.done,
              autofillHints: const [AutofillHints.email],
              onFieldSubmitted: (_) => _send(),
              validator: (v) {
                final t = v?.trim() ?? '';
                return t.isEmpty || !t.contains('@') || !t.contains('.')
                    ? 'Enter a valid email address'
                    : null;
              },
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(
                _error!,
                style: const TextStyle(color: AuthColors.error, fontSize: 13),
              ),
            ],
            const SizedBox(height: 24),
            AuthButton(
              label: 'Send reset code',
              isLoading: _loading,
              onPressed: _send,
            ),
          ],
        ),
      ),
    );
  }
}
